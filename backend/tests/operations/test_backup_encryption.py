import base64
import json
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from investment_agent.api.auth import OwnerContext
from investment_agent.operations.backup import BackupError, backup_key_from_env, create_backup, export_personal, generate_key
from investment_agent.operations.restore import BackupCorrupt, personal_drill, read_personal_export, restore_local, verify_backup
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository
from investment_agent.services.system_health import backup_drill

NOW = datetime(2026, 11, 9, 13, 0, tzinfo=timezone.utc)
OWNER = OwnerContext("owner-1", "owner", "test")
KEY = base64.urlsafe_b64decode(generate_key())
SECRET = "SO-LIEU-RIENG-123456789"


@pytest.fixture
def repo():
    r = PersonalRepository("owner-1", MemoryDocumentStore())
    r.write(OWNER, "journal", "main", {"note": SECRET}, expected_version=0, request_id="j1")
    return r


@pytest.fixture
def data(tmp_path):
    d = tmp_path / "data"
    d.mkdir()
    (d / "market-symbols.txt").write_text(f"{SECRET}\n", encoding="utf-8")
    db = sqlite3.connect(d / "jobs.sqlite")
    db.execute("create table t(v text)")
    db.execute("insert into t values (?)", (SECRET,))
    db.commit()
    db.close()
    (d / "macro").mkdir()
    (d / "macro" / "cpi.json").write_text("{}", encoding="utf-8")
    return d


def backup(data, tmp_path, repo, key=KEY):
    return create_backup(data, tmp_path / "backups", personal_export=export_personal(repo, OWNER, now=NOW), now=NOW, kind="daily", encryption_key=key).path


def test_nothing_personal_is_readable_in_the_backup(data, tmp_path, repo):
    path = backup(data, tmp_path, repo)
    names = {p.relative_to(path).as_posix() for p in path.rglob("*") if p.is_file()}
    assert {"personal-export.json.enc", "data/jobs.sqlite.enc", "data/market-symbols.txt.enc"} <= names
    assert not {"personal-export.json", "data/jobs.sqlite", "data/market-symbols.txt"} & names
    for p in path.rglob("*"):
        if p.is_file():
            assert SECRET.encode() not in p.read_bytes(), p.name
    manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["encryption"] == "aes-256-gcm-1" and manifest["personal_export"] is True


def test_checksums_can_be_checked_without_the_key(data, tmp_path, repo):
    assert verify_backup(backup(data, tmp_path, repo))["kind"] == "daily"


def test_with_the_key_everything_comes_back(data, tmp_path, repo):
    path = backup(data, tmp_path, repo)
    target = tmp_path / "restored"
    restored = restore_local(path, target, key=KEY)
    assert "data/jobs.sqlite" in restored and (target / "market-symbols.txt").read_text(encoding="utf-8") == f"{SECRET}\n"
    assert sqlite3.connect(target / "jobs.sqlite").execute("select v from t").fetchone() == (SECRET,)
    assert read_personal_export(path, key=KEY)["owner_uid"] == "owner-1"


def test_no_key_or_a_wrong_key_opens_nothing(data, tmp_path, repo, monkeypatch):
    monkeypatch.delenv("BACKUP_ENCRYPTION_KEY", raising=False)
    path = backup(data, tmp_path, repo)
    with pytest.raises(BackupError):
        read_personal_export(path)
    with pytest.raises(BackupError):
        read_personal_export(path, key=b"0" * 32)
    target = tmp_path / "wrong"
    with pytest.raises(BackupError):
        restore_local(path, target, key=b"0" * 32)


def test_files_cannot_be_swapped_inside_a_backup(data, tmp_path, repo):
    path = backup(data, tmp_path, repo)
    (path / "personal-export.json.enc").write_bytes((path / "data" / "jobs.sqlite.enc").read_bytes())
    with pytest.raises(BackupCorrupt):  # the checksum catches it first
        verify_backup(path)


def test_the_key_comes_from_the_environment_and_a_bad_one_is_refused(monkeypatch):
    monkeypatch.delenv("BACKUP_ENCRYPTION_KEY", raising=False)
    assert backup_key_from_env() is None
    good = generate_key()
    monkeypatch.setenv("BACKUP_ENCRYPTION_KEY", good)
    assert backup_key_from_env() == base64.urlsafe_b64decode(good)
    monkeypatch.setenv("BACKUP_ENCRYPTION_KEY", "ngan-qua")
    with pytest.raises(BackupError):
        backup_key_from_env()


def test_the_drill_and_personal_compare_read_an_encrypted_backup_using_the_environment(data, tmp_path, repo, monkeypatch):
    key = generate_key()
    monkeypatch.setenv("BACKUP_ENCRYPTION_KEY", key)
    path = backup(data, tmp_path, repo, key=base64.urlsafe_b64decode(key))
    assert personal_drill(path, repo, OWNER)["ok"] is True
    out = backup_drill(tmp_path / "backups", data, now=NOW + timedelta(days=1), repo=repo, owner=OWNER, force=True)
    assert out["ok"] is True and out["files"] >= 2 and out["personal"]["ok"] is True


def test_the_drill_reports_a_missing_key_as_a_failure(data, tmp_path, repo, monkeypatch):
    backup(data, tmp_path, repo)
    monkeypatch.delenv("BACKUP_ENCRYPTION_KEY", raising=False)
    out = backup_drill(tmp_path / "backups", data, now=NOW + timedelta(days=1), force=True)
    assert out["ok"] is False and out["error"]


def test_older_backups_without_encryption_still_restore(data, tmp_path, repo):
    path = create_backup(data, tmp_path / "backups", personal_export=export_personal(repo, OWNER, now=NOW), now=NOW, kind="daily").path
    assert (path / "personal-export.json").is_file()
    assert read_personal_export(path)["owner_uid"] == "owner-1"
    assert "data/jobs.sqlite" in restore_local(path, tmp_path / "old")


def test_the_scheduled_command_writes_no_backup_without_a_key(tmp_path, monkeypatch, capsys):
    from investment_agent import cli
    monkeypatch.delenv("BACKUP_ENCRYPTION_KEY", raising=False)
    (tmp_path / "data").mkdir()
    monkeypatch.setattr("sys.argv", ["cli", "backup", "--data-dir", str(tmp_path / "data"), "--backup-dir", str(tmp_path / "backups"), "--kind", "manual"])
    assert cli.main() == 2
    assert json.loads(capsys.readouterr().out)["reason"] == "backup_key_missing"
    assert not (tmp_path / "backups").exists() or not list((tmp_path / "backups").iterdir())


def _statements(d):
    """The stored statements carry the watched tickers in their file names (29/11/2026)."""
    (d / "statements").mkdir()
    (d / "statements" / "ZQX.json").write_text(json.dumps({"symbol": "ZQX", "years": {"2025": {"revenue": "1"}}}), encoding="utf-8")
    (d / "statements-financial").mkdir()
    (d / "statements-financial" / "QBK.json").write_text(json.dumps({"symbol": "QBK"}), encoding="utf-8")
    (d / "statement-revisions").mkdir()
    (d / "statement-revisions" / "ZQX.json").write_text(json.dumps({"symbol": "ZQX", "revisions": []}), encoding="utf-8")


def test_the_stored_statements_are_kept_in_one_sealed_file_that_names_no_ticker(data, tmp_path, repo):
    _statements(data)
    path = backup(data, tmp_path, repo)
    names = {p.relative_to(path).as_posix() for p in path.rglob("*") if p.is_file()}
    assert "data/statements.bundle.zip.enc" in names
    for p in path.rglob("*"):
        assert "ZQX" not in p.as_posix() and "QBK" not in p.as_posix()
        if p.is_file():
            assert b"ZQX" not in p.read_bytes() and b"QBK" not in p.read_bytes(), p.name


def test_the_stored_statements_come_back_file_by_file_with_the_key(data, tmp_path, repo):
    _statements(data)
    path = backup(data, tmp_path, repo)
    target = tmp_path / "restored"
    restored = restore_local(path, target, key=KEY)
    for rel in ("statements/ZQX.json", "statements-financial/QBK.json", "statement-revisions/ZQX.json"):
        assert f"data/{rel}" in restored and (target / rel).read_bytes() == (data / rel).read_bytes()
    assert not [r for r in restored if "bundle" in r] and not list(target.glob("*bundle*"))


def test_without_a_key_the_stored_statements_are_copied_as_they_are(data, tmp_path, repo):
    _statements(data)
    path = create_backup(data, tmp_path / "plain", personal_export=None, now=NOW, kind="daily").path
    assert (path / "data" / "statements" / "ZQX.json").read_bytes() == (data / "statements" / "ZQX.json").read_bytes()
    assert (path / "data" / "statement-revisions" / "ZQX.json").is_file()


def _prices(d):
    """Price files sit in a folder per ticker: the watched ones and the index groups' (29/11/2026)."""
    (d / "prices" / "ZQX").mkdir(parents=True)
    (d / "prices" / "ZQX" / "manifest.json").write_text(json.dumps({"symbol": "ZQX", "revisions": ["r1"]}), encoding="utf-8")
    (d / "prices" / "ZQX" / "r1.parquet").write_bytes(bytes(range(256)) * 4)  # binary, as Parquet is


def test_the_price_files_are_sealed_too_so_no_ticker_shows(data, tmp_path, repo):
    _prices(data)
    path = backup(data, tmp_path, repo)
    names = {p.relative_to(path).as_posix() for p in path.rglob("*") if p.is_file()}
    assert "data/prices.bundle.zip.enc" in names and not [n for n in names if n.startswith("data/prices/")]
    for p in path.rglob("*"):
        assert "ZQX" not in p.as_posix()
        if p.is_file():
            assert b"ZQX" not in p.read_bytes(), p.name


def test_the_price_files_come_back_byte_for_byte_with_the_key(data, tmp_path, repo):
    _prices(data)
    _statements(data)
    path = backup(data, tmp_path, repo)
    target = tmp_path / "restored"
    restored = restore_local(path, target, key=KEY)
    for rel in ("prices/ZQX/manifest.json", "prices/ZQX/r1.parquet", "statements/ZQX.json"):
        assert f"data/{rel}" in restored and (target / rel).read_bytes() == (data / rel).read_bytes()


def _hours(d):
    """Hourly candles, a file per watched ticker (29/12/2026): VNDirect keeps six months, so the older ones cannot be read again."""
    (d / "hours").mkdir()
    (d / "hours" / "ZQX.json").write_text(json.dumps({"symbol": "ZQX", "bars": [{"t": 1, "c": "50"}]}), encoding="utf-8")
    (d / "hours" / "ZQX.tmp").write_text("half written", encoding="utf-8")


def test_the_hourly_candles_are_sealed_without_a_ticker_and_come_back_with_the_key(data, tmp_path, repo):
    _hours(data)
    path = backup(data, tmp_path, repo)
    names = {p.relative_to(path).as_posix() for p in path.rglob("*") if p.is_file()}
    assert "data/hours.bundle.zip.enc" in names and not [n for n in names if n.startswith("data/hours/")]
    for p in path.rglob("*"):
        assert "ZQX" not in p.as_posix() and not (p.is_file() and b"ZQX" in p.read_bytes()), p.name
    target = tmp_path / "restored"
    assert [r for r in restore_local(path, target, key=KEY) if "hours" in r] == ["data/hours/ZQX.json"]
    assert (target / "hours" / "ZQX.json").read_bytes() == (data / "hours" / "ZQX.json").read_bytes()


def test_without_a_key_the_hourly_candles_are_copied_as_they_are(data, tmp_path, repo):
    _hours(data)
    path = create_backup(data, tmp_path / "plain", personal_export=None, now=NOW, kind="daily").path
    assert [p.name for p in (path / "data" / "hours").iterdir()] == ["ZQX.json"]


def _archive(d):
    """A pack of files no longer used and not to be had again (29/12/2026); a zip lists its members' names, here tickers, in the clear."""
    import zipfile
    (d / "archive").mkdir()
    with zipfile.ZipFile(d / "archive" / "intraday-vnstock-2025-2026.zip", "w") as z:
        z.writestr("ZQX-1h.parquet", b"old candles")
    (d / "archive" / "notes.txt").write_text("not a pack", encoding="utf-8")


def test_the_archived_packs_are_sealed_without_a_ticker_and_come_back_with_the_key(data, tmp_path, repo):
    _archive(data)
    path = backup(data, tmp_path, repo)
    names = {p.relative_to(path).as_posix() for p in path.rglob("*") if p.is_file()}
    assert "data/archive.bundle.zip.enc" in names and not [n for n in names if n.startswith("data/archive/")]
    for p in path.rglob("*"):
        assert not (p.is_file() and b"ZQX" in p.read_bytes()), p.name
    target, rel = tmp_path / "restored", "archive/intraday-vnstock-2025-2026.zip"
    assert [r for r in restore_local(path, target, key=KEY) if "archive" in r] == [f"data/{rel}"]
    assert (target / rel).read_bytes() == (data / rel).read_bytes()


def test_without_a_key_the_archived_packs_are_copied_as_they_are(data, tmp_path, repo):
    _archive(data)
    path = create_backup(data, tmp_path / "plain", personal_export=None, now=NOW, kind="daily").path
    assert [p.name for p in (path / "data" / "archive").iterdir()] == ["intraday-vnstock-2025-2026.zip"]


def test_a_bundle_holding_a_path_it_should_not_is_refused(data, tmp_path, repo):
    import io
    import zipfile
    from investment_agent.operations.backup import seal
    _prices(data)
    path = backup(data, tmp_path, repo)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("../escape.txt", "x")
    sealed = path / "data" / "prices.bundle.zip.enc"
    sealed.write_bytes(seal(buf.getvalue(), KEY, "data/prices.bundle.zip"))
    manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))  # checksums made to match, as an attacker would
    from investment_agent.operations.backup import _sha
    for f in manifest["files"]:
        if f["path"] == "data/prices.bundle.zip.enc":
            f["sha256"], f["size"] = _sha(sealed), sealed.stat().st_size
    (path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(BackupCorrupt):
        restore_local(path, tmp_path / "restored2", key=KEY)
    assert not (tmp_path / "escape.txt").exists()


@pytest.mark.parametrize("rel", [r"prices/A\..\..\evil/manifest.json", "prices/../manifest.json", r"prices/FPT/..\..\x.parquet",
                                 "statements/../../x.json", "hours/../../x.json", r"hours/..\x.json", "archive/../x.zip", r"archive/..\x.zip"])
def test_a_path_that_could_leave_the_restore_folder_is_never_part_of_a_bundle(rel):
    from investment_agent.operations.backup import bundle_of
    assert bundle_of(rel) is None
