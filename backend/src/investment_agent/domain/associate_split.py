"""Lợi nhuận tăng nhờ công ty liên kết hay do công ty tự làm ra (owner, 26/12/2026): the change in parent profit split into the share of
associates' and joint ventures' profit, what the group earned itself, and the part belonging to minority holders. The three add up exactly:

    parent profit = associates + (profit after tax − associates) − (profit after tax − parent profit)

Two spans: the latest quarter against the same quarter a year before, and the last four quarters against the four before. The associates
line comes already taxed and is no cash until dividends are paid. A line missing in any quarter of a span: the span is not worked out.
"""

from decimal import ROUND_HALF_UP, Decimal

SPANS = {"quarter": 1, "year": 4}
ORDER = ("only_associates", "partly", "cushioned", "own", "dragged", "flat")


def _back(quarter: str, n: int) -> str:
    i = int(quarter[:4]) * 4 + int(quarter[-1]) - 1 - n
    return f"{i // 4}-Q{i % 4 + 1}"


def _associates(row: dict) -> Decimal | None:
    if row.get("associates") is None and row.get("associates_before") is None:
        return None
    return Decimal(row.get("associates") or 0) or Decimal(row.get("associates_before") or 0)  # BVH still fills the older layout's line


def _sums(quarters: dict[str, dict], keys: list[str]) -> dict | None:
    rows = [quarters.get(k) or {} for k in keys]
    if any(r.get("npat") is None or r.get("npat_parent") is None or _associates(r) is None for r in rows):
        return None
    npat, parent = (sum((Decimal(r[k]) for r in rows), Decimal(0)) for k in ("npat", "npat_parent"))
    associates = sum((_associates(r) for r in rows), Decimal(0))
    return {"parent": parent, "associates": associates, "own": npat - associates, "minority": parent - npat, "npat": npat}


def _reading(parent: Decimal, associates: Decimal) -> str:
    if parent > 0:
        return "own" if associates <= 0 else "only_associates" if associates >= parent else "partly"
    if parent < 0:
        return "cushioned" if associates > 0 else "dragged" if associates < 0 else "own"
    return "flat"


def associate_split(quarters: dict[str, dict], span: str) -> dict:
    """status ok; none: no associates' profit in either period; no_line: the source gives no such line (banks, brokers); missing: a quarter
    lacks figures. reading: only_associates when without the associates' change parent profit would not have risen."""
    n = SPANS[span]
    have = [q for q, r in quarters.items() if r.get("npat_parent") is not None]
    if not have:
        return {"status": "missing", "quarter": None}
    quarter = max(have)
    if _associates(quarters[quarter]) is None:
        return {"status": "no_line", "quarter": quarter}
    now = _sums(quarters, [_back(quarter, i) for i in range(n)])
    base = _sums(quarters, [_back(quarter, 4 + i) for i in range(n)])
    if now is None or base is None:
        return {"status": "missing", "quarter": quarter}
    if now["associates"] == 0 == base["associates"]:
        return {"status": "none", "quarter": quarter}
    change = {k: now[k] - base[k] for k in ("parent", "associates", "own", "minority")}
    ratio = lambda a, b: format((a / b).quantize(Decimal("0.0001"), ROUND_HALF_UP) + 0, "f") if b > 0 else None  # + 0: never "-0"
    return {"status": "ok", "quarter": quarter, "reading": _reading(change["parent"], change["associates"]),
            "now": {k: format(now[k], "f") for k in ("parent", "associates")}, "base": {k: format(base[k], "f") for k in ("parent", "associates")},
            "change": {k: format(v, "f") for k, v in change.items()},
            "growth": ratio(change["parent"], base["parent"]),
            "part_of_rise": ratio(change["associates"], change["parent"]) if 0 < change["associates"] < change["parent"] else None,
            "part_of_profit": ratio(now["associates"], now["npat"])}
