"""Results worked out from the data folder, kept in memory until any file there changes (owner, 02/01/2027: Bộ lọc tín hiệu and the clear rules
read thousands of files again on every view). One result a name and folder: the newest. Each caller gets its own copy, so changing it does
no harm; one caller at a time works a result out and the others wait for it. A failure is not kept."""

from __future__ import annotations

import pickle
import threading
from collections.abc import Callable
from pathlib import Path
from typing import TypeVar

from .data_stamp import data_stamp

T = TypeVar("T")
_KEPT: dict[tuple[str, str], tuple[tuple, bytes]] = {}
_LOCKS: dict[tuple[str, str], threading.Lock] = {}


def kept(name: str, data_dir: Path, work: Callable[[], T], *asked, stamp: str | None = None) -> T:
    """work()'s result for this version of data_dir and `asked`: everything else it depends on (the day, a setting of the owner).
    stamp: data_stamp(data_dir) when the caller already has it. It is taken before the work, so a file changed meanwhile asks for it again."""
    place = (name, str(Path(data_dir).resolve()))
    key = (stamp or data_stamp(data_dir), *asked)
    with _LOCKS.setdefault(place, threading.Lock()):
        hit = _KEPT.get(place)
        if hit is None or hit[0] != key:
            hit = _KEPT[place] = (key, pickle.dumps(work(), protocol=pickle.HIGHEST_PROTOCOL))
    return pickle.loads(hit[1])
