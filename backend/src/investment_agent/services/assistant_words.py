"""What a typed question asks for, by keywords (no AI): the web assistant's reading (apps/web/src/lib/assistant.ts) for the Telegram bot.
Both run the same cases (assistant-cases.json); a word added on one side belongs on the other. Opening a page exists on the web only:
the public subjects (market, macro, gold, war, margin, season), pages there, are answered here."""

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Intent:
    kind: str  # today, portfolio, money_in, theses, report, health, market, macro, gold, war, margin, season, stock, unknown
    symbol: str | None = None
    focus: str | None = None  # of a stock: price, valuation, thesis, events, season


# Common words that are also tickers when written in small letters.
STOP = frozenset("lai lo ban mua co tuc gia thi nao hom nay the toi con sap ngay tin von quy".split())
SEASON = ("mua bao cao", "bao cao", "ket qua kinh doanh", "kqkd", "bctc", "loi nhuan")
FOCUS = (("valuation", ("dinh gia", "re", "dat", "p/e", "pe", "pb")), ("thesis", ("luan diem", "kich ban", "chi bao")),
         ("events", ("su kien", "co tuc", "dhcd", "dai hoi")), ("season", SEASON))
QUESTIONS = (("money_in", ("dao han", "tien sap ve", "tien ve", "co tuc", "lai tien gui")),
             ("theses", ("luan diem", "den xau", "chi bao xau", "xem lai")),
             ("report", ("ban tin", "sau phien", "bao cao phien")),
             ("season", SEASON),  # after the brief, whose words are longer
             ("war", ("chien su", "chien tranh", "trung dong", "iran", "israel", "hormuz", "gia dau", "brent", "wti", "bitcoin")),
             ("gold", ("vang", "sjc", "nhan tron")),
             ("margin", ("margin", "du no", "ky quy")),
             ("market", ("thi truong", "vn-index", "vnindex", "vn index", "khoi ngoai", "thanh khoan", "do rong", "chau a", "p/e", "p/b", "pe", "pb")),
             ("macro", ("vi mo", "lai suat", "loi suat", "lam phat", "cpi", "ty gia", "tin dung", "tai khoa", "tien te")),
             ("health", ("loi", "suc khoe he thong", "he thong", "nguon du lieu", "lich chay")),
             ("today", ("can de y", "hom nay co gi", "can lam", "viec can", "canh bao")),
             ("portfolio", ("lai lo", "lai", "lo", "danh muc", "tai khoan", "hom nay")))


def plain(text: str) -> str:
    """Lower case without Vietnamese accents."""
    bare = "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))
    return " ".join(bare.replace("đ", "d").replace("Đ", "D").lower().split())


def _first(t: str, groups) -> str | None:
    return next((name for name, words in groups if any(re.search(rf"(?<![a-z0-9]){re.escape(w)}(?![a-z0-9])", t) for w in words)), None)


def find_symbol(text: str, symbols) -> str | None:
    """The ticker a question names: in capitals, or in any case unless it is a common word."""
    known = set(symbols)
    for raw in re.split(r"[^A-Za-z0-9]+", text):
        if raw.upper() in known and (raw == raw.upper() or raw.lower() not in STOP):
            return raw.upper()
    return None


def parse(text: str, symbols) -> Intent:
    t = plain(text)
    if symbol := find_symbol(text, symbols):
        return Intent("stock", symbol, _first(t, FOCUS) or "price")
    return Intent(_first(t, QUESTIONS) or "unknown")
