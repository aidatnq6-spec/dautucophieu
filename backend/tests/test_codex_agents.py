"""Hướng dẫn cho Codex (owner, 18/12/2026): AGENTS.md built from the Claude project block, with a Codex head that keeps it off local files."""

from pathlib import Path

from investment_agent.codex_agents import agents_text, main

REPO = Path(__file__).resolve().parents[2]


def claude_block() -> str:
    text = (REPO / "docs" / "claude-project-instructions.md").read_text(encoding="utf-8")
    return text.split("```text\n", 1)[1].split("\n```", 1)[0]


def test_the_codex_text_keeps_every_rule_of_the_claude_block_after_its_opening():
    text, block = agents_text(), claude_block()
    rest = block.split("\n\n", 1)[1]  # the opening paragraph names Claude Desktop; everything after it is shared
    assert rest in text and "Claude Desktop" not in text


def test_the_codex_head_names_both_routes_and_keeps_codex_off_local_files_and_the_web():
    head = agents_text().split("NGUỒN SỐ LIỆU", 1)[0]
    assert "dautucophieu-cong-khai" in head and "Dữ liệu công khai HOSE" in head
    for kept_off in ("data/", ".env.local", "logs/", "backups/", "Firestore"):
        assert kept_off in head
    assert "không sửa tệp" in head.lower() and "web" in head


def test_main_writes_agents_md_into_the_folder_given(tmp_path, capsys):
    assert main([str(tmp_path / "codex-hose")]) == 0
    written = (tmp_path / "codex-hose" / "AGENTS.md").read_text(encoding="utf-8")
    assert written == agents_text() + "\n"


def test_main_prints_its_vietnamese_note_on_a_cp1252_console_owner_19_12_2026(tmp_path, monkeypatch):
    # Run by hand in Git Bash, stdout is cp1252: the note after writing AGENTS.md failed with UnicodeEncodeError and exit 1
    import io
    import sys
    raw = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(raw, encoding="cp1252"))
    assert main([str(tmp_path / "codex-hose")]) == 0
    sys.stdout.flush()
    assert raw.getvalue().decode("utf-8").startswith("Đã ghi ")
