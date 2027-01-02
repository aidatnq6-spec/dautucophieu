"""Nhắc chiến sự (spec 2027-01-02-nhac-chien-su-design.md): Middle East war headlines from five public RSS feeds, sorted on this machine by
keywords, without AI. Only title, link, paper and time are read. robots.txt of each allows its feed (checked 2027-01-02).

Only a headline that says something happened gets a kind; talk of what may happen, opinion, questions and daily digests get none."""

import re
from datetime import datetime

from investment_agent.brief.news import VN, parse_rss

FEEDS = (("BBC", "https://feeds.bbci.co.uk/news/world/middle_east/rss.xml"), ("France 24", "https://www.france24.com/en/middle-east/rss"),
         ("NPR", "https://feeds.npr.org/1004/rss.xml"), ("Tuổi Trẻ", "https://tuoitre.vn/rss/the-gioi.rss"),
         ("Thanh Niên", "https://thanhnien.vn/rss/the-gioi.rss"))
KINDS = {"iran_hit": "Iran bị tấn công", "iran_attacks": "Iran tấn công", "shipping": "Hormuz và tàu dầu", "oil_site": "Cơ sở dầu khí bị đánh",
         "joins": "Thêm nước tham chiến", "ceasefire": "Ngừng bắn"}

_I = re.I
_US_DATE = re.compile(r"<pubDate>\s*(\d{1,2}/\d{1,2}/\d{4})\s+(\d{1,2}:\d{2}:\d{2})\s*([AP]M)\s*</pubDate>", _I)
_TALK = re.compile(
    r"\?|^(watch|analysis|opinion|explainer|tin tức|tin quốc tế|điểm nóng|chiến sự trung đông ngày)\b|what we know|\b(weigh|consider|threat|warn|urge|vow|plan|could|would"
    r"|might|may|if|call(s|ed|ing)? (for|on)|ready|reasons?|probe|denounce|condemn|criticis|alternatives?)(s|es|ed|ing|en|ens)?\b"
    r"|cân nhắc|chưa có kế hoạch|khả năng|cảnh báo|sẵn sàng|dọa|kêu gọi|đề xuất|đòi|nếu |vì sao|có gì|sau (đợt|cuộc|vụ)|following .*strikes|after .*(strikes|attacks?)\b", _I)
_IRAN = r"\b(?:iran|irgc|tehran)\b"
_REGION = re.compile(r"\b(iran|irgc|tehran|houthis?|hormuz|israel|saudi|kuwait|bahrain|qatar|uae|emirates|oman|iraq|gulf|red sea|middle east)\b"
                     r"|vùng vịnh|vịnh ba tư|biển đỏ|trung đông|ả rập", _I)
_OTHER_WAR = re.compile(r"ukrain|\bnga\b|russia|gaza|cuba|hezbollah|lebanon|li ?băng", _I)
_HIT_VERB = r"(?:strikes?|airstrikes?|struck|attack(?:s|ed)?|bomb(?:s|ed|ing)?|hits?|không kích|tấn công|ném bom|dội bom|nã)"
_IRAN_HIT = re.compile(rf"{_HIT_VERB}\b[^,;:]*{_IRAN}", _I)
_IRAN_ATTACKS = re.compile(rf"{_IRAN}[^;:]*?\b(?:attacks|launch(?:es|ed)|fire[sd]|hits|retaliate[sd]?|responds with (?:missiles|drones|strikes)|tấn công|không kích"
                           r"|phóng (?:tên lửa|uav|drone)|bắn tên lửa|trả đũa|đáp trả|phản công)", _I)
_SHIPS = re.compile(r"\btankers?\b|tàu (chở )?dầu|hormuz", _I)
_SHIPS_ACT = re.compile(r"\b(hit|struck|attack(s|ed)?|seize[sd]?|clos(e|es|ed|ure)|shuts?|block(s|ed|ade)?|bans?|banned|mine[sd]|halt(s|ed)?|reopen(s|ed)?)\b"
                        r"|cấm|đóng|phong tỏa|bị (tấn công|bắn|chặn|bắt)|trúng|rải thủy lôi|mở lại|ngừng", _I)
_OIL_SITE = re.compile(r"refiner(y|ies)|oil ?fields?|(oil|gas|lng) (facilit|plant|terminal|depot|site|hub|infrastructure)\w*|kharg|nhà máy lọc dầu|mỏ (dầu|khí)"
                       r"|(cơ sở|kho|cảng) (dầu|khí|xăng)|đảo kharg", _I)
_OIL_HIT = re.compile(r"\b(hits?|struck|strikes?|attack(s|ed)?|bomb(s|ed)?|ablaze|on fire)\b|tấn công|không kích|trúng|bốc cháy|đánh", _I)
_JOINS = re.compile(r"\b(joins?|joined|enters?|entered) (the )?(war|strikes|conflict|attacks?|fight)\b|tham chiến|tham gia (không kích|tấn công|chiến sự)", _I)
_CEASEFIRE = re.compile(r"cease-?fire|\btruce\b|ngừng bắn|đình chiến|ngưng bắn", _I)
_CEASEFIRE_ACT = re.compile(r"\b(agree[sd]?|announce[sd]?|declare[sd]?|begins?|began|takes? effect|accept(s|ed)?|sign(s|ed)?|reach(es|ed)?|collapse[sd]?|breaks?|broken|ends?|ended)\b"
                            r"|đồng ý|đạt|tuyên bố|chấp nhận|ký|có hiệu lực|bắt đầu|đổ vỡ|sụp đổ|kết thúc", _I)


def kinds_of(title: str) -> set[str]:
    if _TALK.search(title) or not _REGION.search(title):
        return set()
    out = set()
    for clause in re.split(r"[;,:]|\bas\b", title, flags=_I):
        if _IRAN_HIT.search(clause):
            out.add("iran_hit")
        elif _IRAN_ATTACKS.search(clause):
            out.add("iran_attacks")
    if re.match(rf"\W*{_IRAN}", title, _I) and _IRAN_ATTACKS.search(title):  # "Iran trả đũa Mỹ, tấn công …"
        out.add("iran_attacks")
        out.discard("iran_hit")
    other = _OTHER_WAR.search(title) is not None
    if _SHIPS.search(title) and _SHIPS_ACT.search(title) and not other:
        out.add("shipping")
    if _OIL_SITE.search(title) and _OIL_HIT.search(title) and not other:
        out.add("oil_site")
    iran = re.search(_IRAN, title, _I) is not None
    if iran and _JOINS.search(title):
        out.add("joins")
    if (iran or re.search("houthi", title, _I)) and _CEASEFIRE.search(title) and _CEASEFIRE_ACT.search(title) and not other:
        out.add("ceasefire")
    return out


def _vn_dates(xml: str) -> str:
    """Tuổi Trẻ writes "1/2/2027 2:58:00 PM" with no zone: month first, Vietnam time."""
    def say(m: re.Match) -> str:
        at = datetime.strptime(f"{m[1]} {m[2]} {m[3].upper()}", "%m/%d/%Y %I:%M:%S %p").replace(tzinfo=VN)
        return f"<pubDate>{at.strftime('%d')} {'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[at.month - 1]} {at.strftime('%Y %H:%M:%S')} +0700</pubDate>"
    return _US_DATE.sub(say, xml)


def fetch_war_news(get) -> tuple[list[dict], list[str]]:
    """Every headline of the five feeds with its kinds, and the papers that did not answer. An answer without one item is not an error."""
    items, failed = [], []
    for source, url in FEEDS:
        try:
            items += [{**i, "kinds": sorted(kinds_of(i["title"]))} for i in parse_rss(_vn_dates(get(url)), source)]
        except Exception:  # noqa: BLE001 - one paper down must not stop the others; it is named in the note and in the log
            failed.append(source)
    return items, failed
