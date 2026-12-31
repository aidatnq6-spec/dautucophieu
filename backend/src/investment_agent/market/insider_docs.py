"""Số lượng giao dịch nội bộ đọc từ văn bản HOSE (owner, 26/11/2026; docs/superpowers/specs/2026-11-26-so-luong-tu-van-ban-hose-design.md).

Many of VNDirect's insider notices carry no kind or volume; the figures are in the PDF attached to the HOSE notice. The after-close
run downloads those PDFs for watched tickers, reads them on this machine (OCR for scans, never a model) and takes a volume only
when the document's own figures add up: held before ± traded = held after, to the share. Readings live in
data/insider-docs/<HOSE news id>.json, one per notice, read once; insider_deals fills what VNDirect lacks from them at read time.
"""

import json
import os
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Callable
from urllib.parse import quote

MEDIA = "https://api.hsx.vn/m/api/v1/1/mediafiles/1/{id}?pageIndex=1&pageSize=100&year=0"
STATIC = "https://staticfile.hsx.vn/"
LIMIT = 30
MAX_FILES = 8
LETTERS_LOST = 0.05  # share of letters with a Vietnamese mark: 2-4% in a layer that lost them, 6% and more in sound forms (475 files, 31/12/2026)
MAX_BYTES = 15 * 1024 * 1024
PAUSE = 1.0
# The reader's version: every notice an older reader read is read again once by a newer one (2: labels broken across lines, the
# long form, commas in counts; 3: negotiated transfers apart, so a transfer an older reader took for a purchase is corrected;
# 4: "g1u", gifts stated as "tặng", the traded line without "đã", total rows without separators; 26/11/2026; 5: a holding under a
# thousand shares, a 0 inside a misread word, "đã bán/Number", "Số lượng cổ phiếu/ Number of shares traded", OCR noise at a label's
# line end, "gu" for "giu", shares put into another company as capital, the kind after a label broken across lines; 21/12/2026; 6: a second way
# through the English half of the form and split counts, only where the first way took nothing, so what reader 5 took stands;
# 28/12/2026; 7: a kind broken across lines, more broken labels, nothing traded said in words, a person who traded nothing beside others
# who did; every refusal is read again once, what reader 5 took stands; owner, 31/12/2026; 8: reports on rights to buy shares, ESOP's and a
# shareholder's; owner, 31/12/2026; 9: notices titled "quyền mua", rights sold told apart from shares sold, a text layer that lost its Vietnamese
# letters read again from the page image; owner, 31/12/2026). A failed fetch keeps the older reading.
READER = 9
_NEWS = re.compile(r"^https://(?:www\.)?hsx\.vn/.+/(\d{1,12})$")
_ID = re.compile(r"^\d{1,12}$")
# A share count as printed in Vietnamese ("20.623.635"), with commas as some reports print it ("564,696"), a bare 0, or under a
# thousand with its unit after it ("107 cổ phiếu"); percentages ("1,84", "564,696%"), item numbers and a digit inside a misread
# word ("o0wnership") never match.
_COUNT = re.compile(r"(?<![\w.,])(\d{1,3}(?:\.\d{3})+|\d{1,3}(?:,\d{3})+|0(?![^\W\d])|\d{1,3}(?=\s*(?:co\s+phieu|co\s+phan|cp)\b))"
                    r"(?![\d.,]*\d)(?!\s*%)")
# Where an item ends: the next line opening with an item number ("6.", "| 7.") or a bullet ("- ").
_ITEM_END = re.compile(r"\n[|\s]*(?:[1-9]\d?(?:\.\s|\s)|-\s)")  # "21.273.635" opening a line is a figure, not item 21; no item 0
# Labels may break across lines (the long form, Phụ lục XV) and OCR may misread "hien" ("bien") or "giu" ("g1u"); "... thuc hien
# chung quyen" (covered warrants) is another item. OCR may leave a few marks of the margin at a line's end ("thuc hien ic(").
# Shares put into another company as capital: "... sau khi thuc hien chuyen quyen so huu".
_MARGIN = r"(?:[ \t]+\S{1,4}(?=\n))?"
_BEFORE = re.compile(r"nam\s+g[i1l]?u\s+truoc\s+khi\s+thuc\s+\w+" + _MARGIN + r"\s+giao\s+dich")
_AFTER = re.compile(r"nam\s+g[i1l]?u\s+sau\s+khi\s+thuc\s+(?:\w+" + _MARGIN + r"\s+giao\s+dich|hien\s+chuyen\s+quyen\s+so\s+huu)")
# "Số lượng cổ phiếu đã giao dịch" (some reports leave out "đã"), or in the long form "Số lượng cổ phiếu/chứng chỉ quỹ/chứng quyền
# có bảo đảm đã giao dịch"; "Số lượng cổ phiếu/ Number of shares traded"; "Số lượng cổ phiếu đã (nhận) chuyển quyền sở hữu"
_TRADED_INSIDER = re.compile(r"so\s+luong\s+co\s+phie+u(?:(?:/chung\s+chi\s+quy/chung\s+quyen\s+co\s+bao\s+dam)?\s+(?:da\s+)?giao\s+dich"
                             r"|\s+da\s+(?:nhan\s+)?chuyen\s+quyen\s+so\s+huu|/[^\n:]{0,30}shares\s+traded)")
_TRADED_GROUP = re.compile(r"so luong co phieu da mua/ban")
# an organisation's report: "Số lượng cổ phiếu đã Mua: 141.000", "... đã bán/Number of shares traded"; "đã mua/bán" is a group's
_TRADED_STATED = re.compile(r"so luong co phieu da (mua|ban)\b(?!/(?:mua|ban)\b)")
_KIND = re.compile(r"loai giao dich d[ao] thuc hien[^:]{0,300}?:\s*\W*(nhan\s+chuyen\s+quyen\s+so\s+huu|chuyen\s+quyen\s+so\s+huu|"
                   r"nhan\s+chuyen\s+nhuong|chuyen\s+nhuong|mua|ban|duoc cho|duoc tang|cho|tang)\b")


def _stated_kind(plain: str) -> str | None:
    """The kind the report states as done; OCR may break it across lines ("nhan chuyen / nhuong")."""
    return re.sub(r"\s+", " ", m.group(1)) if (m := _KIND.search(plain)) else None


_ESOP_METHOD = "mua truc tiep tu to chuc phat hanh"
_GIFT_METHOD = re.compile(r"phuong thuc giao dich[^\n]*cho/tang")  # "... do cho/tặng", "... do được cho/tặng"
# What the stated kind means: (holding goes up, kind when it is not a trade on the exchange): a gift, or a transfer agreed between
# two parties and settled through VSDC (owner, 26/11/2026)
_STATED = {"mua": (True, None), "ban": (False, None), "duoc cho": (True, "Nhận tặng"), "cho": (False, "Cho tặng"),
           "duoc tang": (True, "Nhận tặng"), "tang": (False, "Cho tặng"),
           "nhan chuyen nhuong": (True, "Nhận chuyển nhượng"), "chuyen nhuong": (False, "Chuyển nhượng"),
           # shares put into another company as capital, outside the exchange: a transfer (owner, 21/12/2026)
           "nhan chuyen quyen so huu": (True, "Nhận chuyển nhượng"), "chuyen quyen so huu": (False, "Chuyển nhượng")}
MISSING = "thiếu số trước, đã giao dịch hoặc sau"
MISMATCH, NOTHING = "cộng trừ không khớp", "không giao dịch cổ phiếu nào"
MIXED = "các tệp khác loại"  # why a notice of several kinds was refused until 28/12/2026; it is now kept as one part per kind
# The second way (owner, 28/12/2026), over the plain text. Most forms are bilingual and print each figure twice: the English half of a
# label is often whole where OCR broke the Vietnamese one, and the other way round ("afier the iransaction", "ircinsaclion").
_BEFORE_EN = re.compile(r"\bbe\S{2,5}\s+the\s+(?:\W{1,4}\s+)?[it1]\w+")
_BEFORE_CUT = re.compile(r"(?:nam\s+g\w{0,3}|\bco\s+phie+u)\s+truoc\s+khi\s+t\w+\s+\w+\s+giao\b")  # "... thuc hien giao: 8.244.495", the label cut short
_AFTER_CUT = re.compile(r"(?:nam\s+g\w{0,3}|\bco\s+phie+u\s+giu)\s+sau\s+khi\s+t\w+\s+\w+\s+giao\w?\b")
_AFTER_EN = re.compile(r"\ba\w{2,4}r\s+(?:the\s+)?\w{0,2}ransac\w+")
_TRADED_EN = re.compile(r"\b(?:shares|certif\w+|warran\w+)\s+(?:being\s+)?[it1]?raded\b")
_TRADED_LONG = re.compile(r"\bs\w{1,2}\s*luong\.?\s+co\s+phie+u[^:\d]{0,80}?\bd[ao]\s+(?:gia\w\s+dic\S?|mua\b|ban\b)")
_WITH_RELATED = re.compile(r"lien\s+quan|executor|af\S{0,3}liat|related\s+person")
_KIND_EN = re.compile(r"\bexecut\w*[^:]{0,300}:[^\n]{0,40}?\b(purchase|buy|sell|mua|ban)\b|/swap\w*\W{1,6}(mua|ban)\b")
_KIND_ASKED = re.compile(r"loai\s+giao\s+d\w+\s+d[ao]\b|\bexecu\w*\s*[(:.]")
_KIND_RECEIVED = re.compile(r"\bexecu\w*\s*[:.][^\n]{0,40}/\s*to\s+be\s+transferred\b")  # a text layer with no Vietnamese letters left
# "Loại giao dịch đã thực hiện: Không", "... executed. Không phát sinh": nothing traded, said in words, the count left blank
_NONE_SAID = re.compile(r"(?:\bd[ao]\s+(?:giao\s+dich|thuc\s+hien)|\btraded|\bexecu\w*)\b[^:]{0,300}?[:.]\s*khong(?:\s+(?:co|phat\s+sinh|giao\s+dich|thuc\s+hien))?\s*(?:[.\n]|$)")
_FROM_ISSUER_EN = re.compile(r"direct\w*\s+(?:purchase\s+)?from\s+the\s+issu")
# A count OCR split ("327 708", "301 .216") or whose last 1 it read as a bracket ("906.57]")
_SPLIT_COUNT = re.compile(r"(?<![\w.,])\d{1,3}(?:(?: ?[.,] ?| )\d{3})*(?: ?[.,] ?| )(?:\d{3}|\d\d[\]|])(?![\d\w]|[.,]\d)(?! *%)")


def _plain(text: str) -> str:
    """Lower case without accents, đ as d, spaces collapsed within lines: OCR gets accents wrong far more often than letters."""
    text = unicodedata.normalize("NFD", text or "").replace("đ", "d").replace("Đ", "D")
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return "\n".join(re.sub(r"[ \t]+", " ", line) for line in text.splitlines())


_NEXT_LABEL = re.compile(r"so\s+luong")
_RELATED = re.compile(r"^[^:]{0,200}nguoi\s+co\s+lien\s+quan")


def _count(text: str, label: re.Pattern) -> tuple[int | None, re.Match | None]:
    """The first share count inside the item a label opens, with that label; each place the label appears is tried in turn,
    except the totals with related persons. The item stops at the next "Số lượng ..." label, so a figure left blank is not
    taken from the line below."""
    for m in label.finditer(text):
        rest = text[m.end():]
        if _RELATED.match(rest):
            continue
        end = _ITEM_END.search(rest)
        part = rest[:end.start() if end else 400][:400]
        part = part[:nxt.start()] if (nxt := _NEXT_LABEL.search(part)) else part
        found = _COUNT.search(part)
        if found:
            return int(re.sub(r"[.,]", "", found.group(1))), m
    return None, None


_TOTAL = re.compile(r"tong ca nhom")
# In a total row, also a count printed without separators ("30818296", "-5460500"), as a text layer may give it.
_TABLE_COUNT = re.compile(r"(?<![\d.,])(\d{1,3}(?:\.\d{3})+|\d{1,3}(?:,\d{3})+|\d{4,}|0)(?![\d.,]*\d)(?!\s*%)")


def _group_total(text: str) -> tuple[int, int, int] | None:
    """A foreign investor group's table: the total row's three counts, before, after and traded (a decrease in brackets or with
    a minus sign), on the label's line or the next two; anything but exactly three counts is not taken."""
    for m in _TOTAL.finditer(text):
        lines = text[m.end():].split("\n")[:3]
        counts = [int(re.sub(r"[.,]", "", c)) for c in _TABLE_COUNT.findall("\n".join(lines))]
        if len(counts) == 3:
            return counts[0], counts[1], counts[2]
    return None


def _counts(plain: str, labels: tuple[re.Pattern, ...]) -> set[int]:
    """Every share count inside the items these labels open, the totals with related persons left out."""
    out = set()
    for label in labels:
        for m in label.finditer(plain):
            rest, ahead = plain[m.end():m.end() + 500], plain[max(0, m.start() - 250):m.start()]
            ahead = ahead[max((x.start() for stop in (_ITEM_END, _NEXT_LABEL) for x in stop.finditer(ahead)), default=0):]
            if _RELATED.match(rest) or _WITH_RELATED.search(ahead):  # the total with related persons, named before or after the label
                continue
            for stop in (_ITEM_END, _NEXT_LABEL, _WITH_RELATED):
                rest = rest[:end.start()] if (end := stop.search(rest)) else rest
            out |= {int(re.sub(r"[.,]", "", c)) for c in _COUNT.findall(rest)}
            out |= {int(re.sub(r"[., ]", "", re.sub(r"[\]|]$", "1", c))) for c in _SPLIT_COUNT.findall(rest)}
    return out


def _second_way(plain: str, title: str, first: str) -> dict:
    """Every figure the items carry, in both languages: taken only when exactly one set of before, traded and after adds up to the share
    and the report's own kind can be read and agrees. A form of a major shareholder asks no kind: its figures give the direction."""
    before, after = _counts(plain, (_BEFORE, _BEFORE_CUT, _BEFORE_EN)), _counts(plain, (_AFTER, _AFTER_CUT, _AFTER_EN))
    traded = _counts(plain, (_TRADED_INSIDER, _TRADED_STATED, _TRADED_GROUP, _TRADED_LONG, _TRADED_EN))
    sets = [(b, t, a) for b in before for t in traded for a in after if t and abs(a - b) == t]
    if not sets:
        same = bool(before & after)
        said = not traded - {0} and _NONE_SAID.search(plain)
        if (traded == {0} and before and (same or not after or said)) or (same and said):
            return {"reason": NOTHING}
        return {"reason": MISMATCH if before and after and traded else first}
    if len(sets) > 1:
        return {"reason": "nhiều bộ số cùng khớp"}
    held, shares, left = sets[0]
    up, rong = left > held, False
    if stated := _stated_kind(plain):
        rises, special = _STATED[stated]
    elif _KIND_RECEIVED.search(plain):
        rises, special = _STATED["nhan chuyen nhuong"]
    elif stated := _KIND_EN.search(plain):
        rises, special = (stated.group(1) or stated.group(2)) not in ("sell", "ban"), None
    elif _KIND_ASKED.search(plain):
        return {"reason": "không đọc được loại giao dịch"}
    else:
        rises, special = up, None
        item = next((plain[m.end():] for label in (_TRADED_GROUP, _TRADED_LONG) if (m := label.search(plain))), "")
        item = item[item.find(":") + 1:]
        item = item[:cut.start()] if (cut := _AFTER.search(item)) else item[:500]
        rong = bool(re.search(r"\bmua\b", item)) and bool(re.search(r"\bban\b", item))
    if rises != up:
        return {"reason": "chiều không khớp"}
    kind = special or ("Mua" if up else "Bán")
    if kind == "Mua" and ("esop" in _plain(title) or _ESOP_METHOD in plain or _FROM_ISSUER_EN.search(plain)):
        kind = "ESOP"
    return {"kind": kind, "shares": shares, "before": held, "after": left, "rong": rong}


# Reports on rights to buy shares (owner, 31/12/2026). "du kien nam giu sau": the holding is only expected, the shares not yet delivered.
RIGHTS = "Thực hiện quyền mua"
_RIGHTS_BEFORE = re.compile(r"nam\s+giu\s+truoc\s+khi\s+(?:giao\s+dich|thuc\s+hien)\s+quyen\s+mua")
_RIGHTS_AFTER = re.compile(r"(du\s+kien\s+)?nam\s+giu\s+sau\s+khi\s+thuc\s+hien\s+quyen\s+mua")
_RIGHTS_DONE = re.compile(r"so\s+luong\s+quyen\s+mua\s+da\s+(?:thuc\s+hien|nhan\s+chuyen\s+nhuong)")
_NEW_SHARES = re.compile(r"duoc\s+mua\s+(\d{1,3}(?:[.,]\d{3})*)\.?\s*co\s+phieu\s+moi")
_ALSO_HOLDS = re.compile(r"\(\s*bao\s+gom([^)]*)\)")


def _number(text: str) -> int:
    return int(re.sub(r"[.,]", "", text))


def _rights_way(plain: str, title: str) -> dict | None:
    """A report on rights to buy shares; None when it is not one. The volume is the shares bought (the new shares a shareholder's rights gave,
    never the number of rights), taken when before + bought = after to the share. An ESOP report's "after" is only expected: it serves that sum
    and is kept as expected, never as held. When it names other purchases ("bao gồm ..."), all of them together must make it up."""
    before, after_label = _count(plain, _RIGHTS_BEFORE)[0], _RIGHTS_AFTER.search(plain)
    if not after_label or not _RIGHTS_BEFORE.search(plain):
        return None
    after = _count(plain, _RIGHTS_AFTER)[0]
    items = []
    for m in _RIGHTS_DONE.finditer(plain):
        rest = plain[m.end():m.end() + 400]
        items.append(rest[:min((e.start() for stop in (_ITEM_END, _NEXT_LABEL) if (e := stop.search(rest))), default=None)])
    new = [_number(m.group(1)) for item in items for m in _NEW_SHARES.finditer(item)]
    traded = sum(new) if new else next((_number(c.group(1)) for item in items if (c := _COUNT.search(item))), None)
    if before is None or after is None or traded is None:
        return {"reason": MISSING}
    if traded == 0 and after == before:
        return {"reason": NOTHING}
    named = _ALSO_HOLDS.search(plain[after_label.end():after_label.end() + 600])
    parts = [_number(c) for c in _COUNT.findall(named.group(1))] if named else []
    if not traded or (before + traded != after and not (traded in parts and before + sum(parts) == after)):
        return {"reason": MISMATCH}
    if _stated_kind(plain) not in (None, "mua"):
        return {"reason": "chiều không khớp"}
    if new and re.search(r"co\s+dong\s+hien\s+huu", plain):
        kind = RIGHTS
    elif not new and ("esop" in _plain(title) or re.search(r"mua\s+co\s+phieu\s+esop", plain)):
        kind = "ESOP"
    else:
        return {"reason": "không đọc được loại giao dịch"}
    if after_label.group(1):
        return {"kind": kind, "shares": traded, "before": before, "after": None, "expected": after, "rong": False}
    return {"kind": kind, "shares": traded, "before": before, "after": after, "rong": False}


# Notices titled "quyền mua" (owner, 31/12/2026): MBB, SSI, HCM, SHB and NLG word the same items in their own ways. A right sold is not a
# share sold: the seller holds as many shares as before, and the volume is a number of rights.
RIGHTS_SOLD, RIGHTS_SELLING = "Bán quyền mua", "Đăng kí bán quyền mua"
BOUGHT = ("Mua", "ESOP", RIGHTS)
BUYBACK = "Công ty mua lại"  # the company buying back its own shares: no insider bought (owner, 31/12/2026)
_RIGHTS_TITLE = re.compile(r"(?<!chung )quyen mua")  # "chứng quyền mua" is a covered warrant
_HELD_BEFORE = re.compile(r"nam\s+g[i1l]?u\s+truoc\s+khi\s+(?:thuc\s+\w+|giao\s+dich)")
_HELD_AFTER = re.compile(r"nam\s+g[i1l]?u\s+sau\s+khi\s+(?:thuc\s+\w+|giao\s+dich|chuyen\s+doi)")
_OF_RIGHTS = re.compile(r"quyen(?:\s+mua)?(?:\s+co\s+phieu)?\s*$")  # "số lượng quyền mua nắm giữ sau ...": rights left, not shares
_RIGHTS_OWNED = re.compile(r"so\s+luong\s+quyen\s+mua(?:(?!dang\s+ky|\bda\b|nam\s+g)[^:\d]){0,200}?(?:truoc\s+giao\s+dich|hien\s+co|(?=[:/]))")
_RIGHTS_TRADED = re.compile(r"so\s+luong\s+quyen(?:(?!dang\s+ky|loai\s+g|nam\s+g)[^:\d]){0,260}?"
                            r"\bda\s+(?:thuc\s+hien|giao\s+dich|(?:ban|(?:nhan\s+)?chuyen\s+nhuong)(?!/(?:mua|ban|cho|nhan)\b))\b")
_WORTH_SHARES = re.compile(r"(?:tuong\s+duong|duoc\s+mua)[^\d(]{0,30}(\d{1,3}(?:[.,]\d{3})*)\.?\s*co\s+phieu")
_RIGHTS_RATIO = re.compile(r"\b(\d{1,3})\s+quyen(?:\s+mua)?\s+duoc\s+mua\s+(\d{1,3})\s+co\s+phieu")
_RIGHTS_KIND = re.compile(r"[:.)]\W{0,6}(thuc\s+hien\s+quyen|nhan\s+chuyen\s+nhuong|chuyen\s+nhuong|mua|ban|duoc\s+cho|duoc\s+tang|cho|tang)\b")


def _about_rights(title: str) -> bool:
    return bool(_RIGHTS_TITLE.search(_plain(title)))


def _items(plain: str, label: re.Pattern) -> list[tuple[re.Match, str]]:
    """Each place a label appears, with the text of its item."""
    out = []
    for m in label.finditer(plain):
        rest = plain[m.end():m.end() + 400]
        out.append((m, rest[:min((e.start() for stop in (_ITEM_END, _NEXT_LABEL) if (e := stop.search(rest))), default=None)]))
    return out


def _holding(plain: str, label: re.Pattern, *, rights: bool = False) -> tuple[int | None, bool, int]:
    """The first count of an item on what is held (shares, or the rights left), whether the document only expects it, and where it ends."""
    for m, item in _items(plain, label):
        ahead = plain[max(0, m.start() - 60):m.start()]
        if bool(_OF_RIGHTS.search(ahead)) != rights or _RELATED.match(item) or not (c := _COUNT.search(item)):
            continue
        around = ahead[max(0, ahead.rfind("so luong")):] + item[:c.start()]
        return _number(c.group(1)), bool(re.search(r"\bdu\s*k|expect", around)), m.end() + c.end()
    return None, False, 0


def _rights_kind(plain: str) -> str | None:
    """The kind stated as done, else as registered: the short form asks it only there."""
    for which in (r"da\s+thuc", r"dang\s+ky"):
        for m in re.finditer(r"loai\s+g\w{1,3}o\s+dich\s+" + which, plain):
            rest = plain[m.end():m.end() + 500]
            said = _RIGHTS_KIND.findall(rest[:end.start()] if (end := _NEXT_LABEL.search(rest)) else rest)
            if said:
                return re.sub(r"\s+", " ", said[-1])
    return None


def _titled_rights(plain: str) -> dict:
    """A notice titled "quyền mua". Rights used: the new shares the document names (or its own ratio gives) make up the holding after, to
    the share. Rights sold: the holding of shares does not change and the rights sold are all of those owned, or leave what the document says."""
    plain = re.sub(r"(?m)^\s*\d{1,2}\s*$\n?", "", plain)  # a page number inside an item
    plain = re.sub(r"(?<=\d{3})([.,]) (?=\d{3}\b)", r"\1", plain)  # "603. 667"
    before, after, done = _holding(plain, _HELD_BEFORE)[0], _holding(plain, _HELD_AFTER), _items(plain, _RIGHTS_TRADED)
    after, expected, end = after
    traded = next((_number(c.group(1)) for _, item in done if (c := _COUNT.search(item))), None)
    if before is None or after is None or traded is None:
        return {"reason": MISSING}
    named = _ALSO_HOLDS.search(plain[end:end + 900])
    parts = list(dict.fromkeys(_number(c) for c in _COUNT.findall(named.group(1)))) if named else []  # once per figure: the English half repeats them
    if traded == 0 and after == before:
        return {"reason": NOTHING}
    held = {"before": before, "after": None, "expected": after, "rong": False} if expected else {"before": before, "after": after, "rong": False}
    said = _rights_kind(plain)
    if said in ("ban", "chuyen nhuong"):
        owned = next((_number(c.group(1)) for _, item in _items(plain, _RIGHTS_OWNED) if (c := _COUNT.search(item))), None)
        left = _holding(plain, _HELD_AFTER, rights=True)[0]
        whole = owned is not None and (owned - traded == left if left is not None else owned == traded)
        if not traded or not whole or after != before + sum(parts):
            return {"reason": MISMATCH}
        return {"kind": RIGHTS_SOLD, "shares": traded, **held}
    if said not in (None, "mua", "thuc hien quyen"):
        return {"reason": "chiều không khớp"}
    new = [_number(m) for _, item in done for m in _WORTH_SHARES.findall(item)]
    if not new and (ratio := _RIGHTS_RATIO.search(plain)) and int(ratio.group(1)):
        new = [traded * int(ratio.group(2)) // int(ratio.group(1))]
    for shares in dict.fromkeys([sum(new), *new]):
        if shares and (before + shares == after or (shares in parts and before + sum(parts) == after)):
            return {"kind": RIGHTS, "shares": shares, **held}
    return {"reason": "không đọc được loại giao dịch" if said is None and after == before else MISMATCH}


_INSIDER_NAMED = re.compile(r"\bnoi bo\s+(\S.*)")


def named_insider(title: str) -> str | None:
    """The insider a notice's title names, without accents, to tell two people apart."""
    m = _INSIDER_NAMED.search(_plain(title).strip())
    return m.group(1) if m else None


def own_kind(d: dict) -> dict:
    """VNDirect gives "Bán" for rights sold too; under a title on rights it is rights that were sold (four originals read, owner, 31/12/2026).
    Its "Mua" there is shares bought from the company with those rights, ESOP's when the title says so: not a purchase on the market, so
    counted like the same reports read from their documents (32 originals read, owner, 31/12/2026)."""
    title = d.get("title") or ""
    plain = _plain(title)
    if d.get("kind") == "Mua" and "mua lai co phieu" in plain and "nguoi noi bo" not in plain:  # treasury shares, or ESOP's from staff who left
        return {**d, "kind": BUYBACK}
    if d.get("kind") == "Mua" and "esop" in plain:  # "cổ phiếu ESOP" too
        return {**d, "kind": "ESOP"}
    kind = {"Bán": RIGHTS_SOLD, "Đăng kí bán": RIGHTS_SELLING, "Mua": RIGHTS}.get(d.get("kind") or "")
    return {**d, "kind": kind} if kind and _about_rights(title) else d


def parse_report(text: str, title: str) -> dict:
    """{kind, shares, before, after, rong} when the report's figures add up, else {reason}. What the first way takes, or finds nothing
    traded in, stands; the second way only looks where it lacks a figure or the figures it took do not add up."""
    plain = _plain(text)
    if _about_rights(title):
        got = _rights_way(plain, title)
        return got if got and "kind" in got else _titled_rights(plain)
    got = _first_way(plain, title)
    if got.get("reason") not in (MISSING, MISMATCH):
        return got
    return _rights_way(plain, title) or _second_way(plain, title, got["reason"])


def _first_way(plain: str, title: str) -> dict:
    before, after = _count(plain, _BEFORE)[0], _count(plain, _AFTER)[0]
    if before is None and after is None and (total := _group_total(plain)):
        before, after, traded = total
        if traded == 0:
            return {"reason": NOTHING}
        if abs(after - before) != traded:
            return {"reason": MISMATCH}
        return {"kind": "Mua" if after > before else "Bán", "shares": traded, "before": before, "after": after, "rong": True}
    stated = _stated_kind(plain)
    traded, label = _count(plain, _TRADED_INSIDER)
    group = False
    if traded is None:
        traded, label = _count(plain, _TRADED_STATED)
        stated = label.group(1) if label else stated
    if traded is None and not stated:
        traded, label = _count(plain, _TRADED_GROUP)
        group = traded is not None
    if before is None or after is None or traded is None:
        return {"reason": MISSING}
    # a 0 beside a holding that changed says nothing for sure (owner, 31/12/2026), unless the kind line says it too: a stock dividend came in
    if traded == 0 and (after == before or _NONE_SAID.search(plain)):
        return {"reason": NOTHING}
    if abs(after - before) != traded:
        return {"reason": MISMATCH}
    if stated and (after > before) != _STATED[stated][0]:
        return {"reason": "chiều không khớp"}
    kind = "Mua" if after > before else "Bán"  # the stated kind when there is one; the figures when its line is unreadable
    if stated and _STATED[stated][1]:
        kind = _STATED[stated][1]  # a gift or a negotiated transfer, not a trade on the market
    elif not stated and _GIFT_METHOD.search(plain):
        kind = "Nhận tặng" if after > before else "Cho tặng"
    rong = False
    if group:
        cut = _AFTER.search(plain, label.end())
        part = plain[label.end():cut.start() if cut else None]
        rong = bool(re.search(r"\bmua\b", part)) and bool(re.search(r"\bban\b", part))
    if kind == "Mua" and ("esop" in _plain(title) or _ESOP_METHOD in plain):
        kind = "ESOP"
    return {"kind": kind, "shares": traded, "before": before, "after": after, "rong": rong}


def news_id(doc_url) -> str | None:
    m = _NEWS.match(str(doc_url or ""))
    return m.group(1) if m else None


def _summed(readings: list[dict]) -> dict:
    """The files of one kind added up; the holding before and after only when there is a single file."""
    one = readings[0] if len(readings) == 1 else {}
    expected = {"expected": one.get("expected")} if any("expected" in r for r in readings) else {}  # the holding after is only expected
    return {**expected, "kind": readings[0]["kind"], "shares": sum(r["shares"] for r in readings), "files": len(readings),
            "rong": any(r["rong"] for r in readings), "before": one.get("before"), "after": one.get("after")}


def _lost_letters(text: str) -> bool:
    """A text layer whose Vietnamese letters are gone ("s hrng c phiu"): some scans carry such a layer (MBB, 28/08/2026)."""
    letters = [c for c in unicodedata.normalize("NFC", text) if c.isalpha()]
    marked = sum(1 for c in letters if c in "đĐ" or unicodedata.decomposition(c))
    return len(letters) >= 200 and marked < LETTERS_LOST * len(letters)


def read_notice(nid: str, title: str, *, get_json: Callable[[str], dict], get_bytes: Callable[[str], bytes],
                pdf_text: Callable[[bytes], list[str]], sleep: Callable[[float], None], now: datetime,
                image_text: Callable[[bytes], list[str]] | None = None) -> dict:
    """One notice's reading; a failing call raises, so nothing is stored and the notice is tried again on the next run. untraded: how
    many of its files (one per person) say nothing was traded; the notice as a whole says so only when every file does. image_text reads
    the pages as images: used only for a file refused on a text layer that lost its letters."""
    untraded = 0

    def done(result=None, reason=None):
        return {"news_id": nid, "title": title, "read_at": now.isoformat(), "result": result, "reason": reason, "untraded": untraded, "reader": READER}
    files = [f for f in (get_json(MEDIA.format(id=nid)).get("data") or {}).get("list") or []
             if str(f.get("fileType") or "").lower() == ".pdf" and str(f.get("filePath") or "").startswith("~/")]
    if not files:
        return done(reason="không có tệp đính kèm")
    if len(files) > MAX_FILES:
        return done(reason=f"có {len(files)} tệp, quá {MAX_FILES}")
    readings = []
    for f in files:
        name = str(f.get("fileName") or "")
        sleep(PAUSE)
        data = get_bytes(STATIC + quote(f["filePath"][2:]))
        if len(data) > MAX_BYTES:
            return done(reason=f"{name}: tệp quá lớn")
        text = "\n".join(pdf_text(data))
        if not text.strip():
            return done(reason=f"{name}: không đọc được chữ")
        got = parse_report(text, title)
        if "reason" in got and got["reason"] != NOTHING and image_text and _lost_letters(text):
            again = parse_report("\n".join(image_text(data)), title)
            got = again if "kind" in again or again["reason"] == NOTHING else got
        if got.get("reason") == NOTHING:
            untraded += 1
            continue
        if "reason" in got:
            return done(reason=f"{name}: {got['reason']}")
        readings.append(got)
    if not readings:
        return done(reason=NOTHING)
    parts = [_summed([r for r in readings if r["kind"] == kind]) for kind in dict.fromkeys(r["kind"] for r in readings)]
    return done(parts[0] if len(parts) == 1 else {"parts": parts})  # buyers and sellers in one notice (owner, 28/12/2026)


class DocStore:
    def __init__(self, data_dir: Path):
        self.root = Path(data_dir) / "insider-docs"

    def _path(self, nid: str) -> Path:
        if not _ID.fullmatch(str(nid)):
            raise ValueError("invalid news id")
        return self.root / f"{nid}.json"

    def read(self, nid: str) -> dict | None:
        path = self._path(nid)
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    def save(self, nid: str, record: dict) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        path = self._path(nid)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)


def _lacking(d: dict) -> bool:
    return d.get("kind") is None or d.get("shares") is None


def _filled(d: dict, part: dict, rec: dict, **more) -> dict:
    if "expected" in part:
        more = {**more, "du_kien": True, "sau_du_kien": part["expected"]}
    return {**d, "kind": d.get("kind") or part["kind"], "shares": part["shares"],
            "tu_van_ban": {"truoc": part["before"], "sau": part["after"], "so_tep": part["files"], "rong": part["rong"],
                           "doc_luc": rec.get("read_at"), **more}}


UNTRADED_FROM = 7  # older readers said "nothing traded" of a whole notice from its first file alone


def _untraded(d: dict, rec: dict | None) -> bool:
    """Registered, and the document says nothing was traded (owner, 31/12/2026): told apart from a missing volume. A kind stated by
    VNDirect contradicts it, so that line stays as it is."""
    return bool(rec) and d.get("kind") is None and d.get("shares") is None and rec.get("reader", 1) >= UNTRADED_FROM \
        and not rec.get("result") and rec.get("reason") == NOTHING


def fill_from_docs(deals: list[dict], docs: DocStore) -> list[dict]:
    """Deals with what VNDirect lacks filled in from accepted readings; VNDirect's own kind and volume are never replaced. A notice
    of several kinds becomes one line per kind, unless VNDirect states a kind of its own: that one stays without a volume. A notice whose
    document says nothing was traded gets khong_giao_dich, its kind and volume still None."""
    out = []
    for d in map(own_kind, deals):
        nid = news_id(d.get("doc_url")) if _lacking(d) else None
        rec = docs.read(nid) if nid else None
        result = (rec or {}).get("result")
        kind = d.get("kind")
        if result and "parts" in result:
            out += [_filled(d, part, rec, tach=True) for part in result["parts"]] if kind is None else [d]
            continue
        # VNDirect's kind, when it has one, must point the same way as the document's (ESOP and rights used are purchases)
        if result and (kind is None or (kind == RIGHTS_SOLD) == (result["kind"] == RIGHTS_SOLD) and (kind in BOUGHT) == (result["kind"] in BOUGHT)):
            d = _filled({**d, "kind": None} if kind == RIGHTS else d, result, rec)  # RIGHTS came from the title: the document knows better
        elif _untraded(d, rec):
            d = {**d, "khong_giao_dich": True}
        out.append(d)
    return out


def _reportable(title: str) -> bool:
    """A result report: not the company buying back its own shares ("mua lại cổ phiếu quỹ / ESOP"), which never adds up as an insider's
    trade (26/11/2026). Reports on rights to buy shares are read since reader 9 (owner, 31/12/2026)."""
    plain = _plain(title)
    return plain.startswith("bao cao") and "mua lai co phieu" not in plain


def _due(rec: dict | None) -> bool:
    if rec is None or rec.get("reader", 1) < 5 or rec.get("reason") == MIXED:
        return True
    if rec["reader"] >= UNTRADED_FROM and str(rec.get("reason")).endswith(NOTHING):
        return False  # every file of it was read
    return rec["reader"] < READER and not rec.get("result")  # readers 6 to 9 change only what reader 5 did not take


def sync_insider_docs(data_dir: Path, symbols: list[str], *, read: Callable[..., dict], limit: int = LIMIT) -> dict:
    """Reads the newest unread HOSE result reports lacking a volume among the stored notices of the given tickers."""
    from .insider_deals import InsiderStore

    store, docs = InsiderStore(data_dir), DocStore(data_dir)
    due, seen = [], set()
    for symbol in symbols:
        try:
            record = store.read(symbol) or {}
        except ValueError:
            continue
        for d in record.get("deals") or []:
            nid = news_id(d.get("doc_url"))
            if (nid and nid not in seen and _lacking(d) and _reportable(d.get("title") or "") and _due(docs.read(nid))):
                seen.add(nid)
                due.append((d.get("date") or "", nid, d.get("title") or ""))
    due.sort(reverse=True)
    out = {"read": 0, "accepted": 0, "rejected": 0, "errors": 0, "left": max(0, len(due) - max(limit, 0))}
    for _, nid, title in due[:max(limit, 0)]:
        try:
            rec = read(nid, title)
        except Exception:
            out["errors"] += 1
            continue
        docs.save(nid, rec)
        out["read"] += 1
        out["accepted" if rec.get("result") else "rejected"] += 1
    return out
