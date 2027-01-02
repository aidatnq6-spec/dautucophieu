"""The version of the data folder, for results kept in memory (owner, 02/01/2027): one short text that changes when any file below it is added,
written again or removed. Every folder counts unless named here, so a source added later cannot leave an old result standing. About 9,000 files take
0.03 second: a folder listing already holds each file's time and size on Windows."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

# Written by the app itself while it runs, and read by no valuation: visits, slow calls, alert marks, databases.
OWN_FOLDERS = frozenset({"usage", "alerts"})
OWN_SUFFIXES = (".sqlite", ".sqlite-wal", ".sqlite-shm", ".sqlite-journal", ".tmp")


def _files(folder: str, skip: frozenset[str]):
    try:
        with os.scandir(folder) as entries:
            found = sorted(entries, key=lambda e: e.name)
    except (FileNotFoundError, NotADirectoryError):
        return
    for e in found:
        try:
            if e.is_dir(follow_symlinks=False):
                if e.name not in skip:
                    yield from _files(e.path, frozenset())
            elif not e.name.endswith(OWN_SUFFIXES):
                s = e.stat()
                yield f"{e.path}|{s.st_mtime_ns}|{s.st_size}\n"
        except FileNotFoundError:
            continue  # removed while listing: the next stamp is another one


def data_stamp(data_dir: Path) -> str:
    version = hashlib.blake2b(digest_size=16)
    for line in _files(str(data_dir), OWN_FOLDERS):
        version.update(line.encode("utf-8", "surrogatepass"))
    return version.hexdigest()


def file_stamp(path: Path) -> tuple[int, int] | None:
    try:
        s = Path(path).stat()
        return s.st_mtime_ns, s.st_size
    except OSError:
        return None
