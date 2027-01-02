"""A result worked out from data/ is kept until any file there changes (owner, 02/01/2027)."""

import os

import pytest

from investment_agent.market.kept import kept


def _write(path, text, tick):
    path.write_text(text, encoding="utf-8")
    os.utime(path, ns=(tick, tick))


def test_kept_until_a_file_or_what_was_asked_changes(tmp_path):
    asked = []
    work = lambda: asked.append(1) or {"rows": [len(asked)]}  # noqa: E731
    _write(tmp_path / "a.json", "1", 10**18)
    assert kept("t", tmp_path, work, "x") == {"rows": [1]}
    assert kept("t", tmp_path, work, "x") == {"rows": [1]}
    _write(tmp_path / "a.json", "2", 2 * 10**18)
    assert kept("t", tmp_path, work, "x") == {"rows": [2]}  # the data changed
    assert kept("t", tmp_path, work, "y") == {"rows": [3]}  # asked with something else
    assert kept("other", tmp_path, work, "y") == {"rows": [4]}


def test_each_caller_gets_its_own_copy(tmp_path):
    first = kept("t", tmp_path, lambda: {"rows": [1]})
    first["rows"].append(2)
    assert kept("t", tmp_path, lambda: None) == {"rows": [1]}


def test_a_failure_is_not_kept(tmp_path):
    with pytest.raises(OSError):
        kept("t", tmp_path, lambda: (_ for _ in ()).throw(OSError()))
    assert kept("t", tmp_path, lambda: 5) == 5
