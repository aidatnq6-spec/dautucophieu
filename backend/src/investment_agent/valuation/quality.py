"""Chất lượng báo cáo: Piotroski F-Score of the latest fiscal year and three warning signs, from the annual lines kept by
market/fundamentals.py (Vnstock free tier). Signs to look into, not a finding of fraud and not a recommendation.

A criterion without the lines it needs is "not evaluated" (passed None), never guessed; a level needs at least 7 evaluated
criteria (8–9 strong, 0–2 weak: Piotroski's cut-offs). The warning-sign thresholds are this application's own rules,
stated on the page, not research cut-offs. Banks, securities firms and insurers report on another structure: not scored.
"""

import math
import re
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from investment_agent.market.company_people import concentration
from investment_agent.valuation.statement_table import altman4_terms, cap_at, fvtpl_reval_net, z_scores, z_zone


FINANCIAL = {"Ngân hàng", "Dịch vụ tài chính", "Bảo hiểm"}
MIN_EVALUATED = 7
RECEIVABLES_GAP = Decimal("0.20")  # receivables growth above revenue growth, in share points
ACCRUAL_SHARE = Decimal("0.10")  # three years of (profit − operating cash flow) against latest total assets
FIN_PROFIT_SHARE = Decimal("0.30")  # financial income less financial expenses against profit before tax, latest year
# Lãi bán khoản đầu tư một lần lớn (owner, 19/12/2026, after VCG 2025: 3.220,2 tỷ on selling Vinaconex ITC, 66% of profit before tax): the
# cash flow's gain from investing activities less the associates' share and the notes' interest and dividends, from this share of the year's
# profit before tax
ONE_OFF_SHARE = Decimal("0.30")
ONE_OFF_NOTES = ("fin_interest", "fin_dividends", "fin_bond_interest")
PAPER_RECEIVED, PAPER_MATERIAL = Decimal("0.50"), Decimal("0.10")  # cash received against financial income; income against profit before tax
PAPER_RULE = (f"tiền thu lãi cho vay, cổ tức và lợi nhuận được chia dưới {PAPER_RECEIVED * 100:.0f}% doanh thu tài chính, khi "
              f"doanh thu tài chính từ {PAPER_MATERIAL * 100:.0f}% lợi nhuận trước thuế (hoặc doanh nghiệp lỗ); lãi bán khoản "
              "đầu tư (như dấu hiệu Lãi bán khoản đầu tư một lần lớn tính) được trừ khỏi doanh thu tài chính trước khi so, vì tiền của nó về ở dòng "
              "thu hồi góp vốn; doanh thu tài chính còn gồm lãi tỷ giá, thu tiền ở dòng khác: đọc thuyết minh")
OTHER_RECEIVABLES_SHARE, OTHER_RECEIVABLES_FLOOR = Decimal("0.10"), Decimal("0.01")  # of total assets; doubling counts above the floor
# Construction in progress (owner, 25/11/2026): growing CIP_YEARS years running to CIP_SHARE of net tangible assets; moved into fixed assets
# when it falls by CIP_DROP from a year it was CIP_MATERIAL of them and the cost of tangible assets rose by at least CIP_COST_SHARE of the fall
CIP_YEARS, CIP_SHARE = 3, Decimal("0.20")
# Tài sản dài hạn tăng mà doanh thu chưa theo (owner, 21/12/2026; Bảng cân đối kế toán, Long Phan): long-term assets (capacity from CAPEX)
# at least LONG_GROWTH times what they were LONG_YEARS years before while net revenue grew LONG_GAP (30 points) less; 7 of 42 tickers then
LONG_YEARS, LONG_GROWTH, LONG_GAP = 3, Decimal("1.5"), Decimal("0.30")
PREPAID_GAP, PREPAID_MATERIAL = Decimal("0.20"), Decimal("0.10")  # growth above revenue's, in share points; the increase against profit before tax
GOODWILL_SHARE = Decimal("0.10")  # goodwill against parent equity (owner, 25/11/2026)
INTEREST_COVER = Decimal(4)  # EBIT over interest expense below this (owner: 3 on 25/11/2026, 4 on 14/12/2026 after CGBA buổi 1)
EQUITY_OUTSIDE = Decimal("0.10")  # equity's change outside profit and shareholder cash against opening equity (owner, 25/11/2026)
MARGIN_SWING = Decimal("0.10")  # the latest gross margin away from the four years before's average, in points (owner, 25/11/2026)
LOW_TAX_RATE = Decimal("0.10")  # tax expense against profit before tax, a profitable year (owner, 25/11/2026)
MINORITY_SHARE = Decimal("0.20")  # profit to non-controlling shareholders against the consolidated profit (owner, 22/12/2026)
MINORITY_SHIFT = Decimal("0.10")  # that share up on three years before, in points (owner, 22/12/2026)
DEFERRED_SHARE = Decimal("0.10")  # deferred tax income against the profit after tax (owner, 22/12/2026)
# Doanh thu tăng vọt, chi phí bán hàng không theo (owner, 13/12/2026; Behind the Numbers buổi 3, SRA 2018): revenue growth from this, and
# selling plus admin costs against revenue at this share of the year before or less
REVENUE_JUMP, COSTS_KEPT = Decimal(1), Decimal("0.5")
# Tiền tăng vốn chạy vào trả trước, đầu tư, cho vay (owner, 13/12/2026; Behind the Numbers buổi 3, SRA 2019 and 2021): the year's cash from
# issuing shares from this share of opening total assets, and the lines below up by this share of it or more
ISSUE_FLOOR, ISSUE_OUTFLOW = Decimal("0.05"), Decimal("0.5")
# Dồn tích dịch chuyển (owner, 13/12/2026; Behind the Numbers buổi 3, SRA 2019): customer receivables and prepayments down from this share of
# total assets, and the long-term lines below up at least as much
SHIFT_SHARE = Decimal("0.05")
SHIFT_FROM = {"ar_customers": "phải thu khách hàng", "prepay_suppliers": "trả trước người bán"}
SHIFT_TO = {"lt_investments": "đầu tư dài hạn", "cip": "XDCB dở dang", "other_receivables_lt": "phải thu khác dài hạn",
            "lt_loans_receivable": "cho vay dài hạn"}
ISSUE_PARTS = {"prepay_suppliers": "trả trước người bán", "lt_investments": "đầu tư dài hạn", "other_receivables": "phải thu khác ngắn hạn",
               "other_receivables_lt": "phải thu khác dài hạn", "st_loans_receivable": "cho vay ngắn hạn", "lt_loans_receivable": "cho vay dài hạn"}
# Thông tư 99 (owner, 29/12/2026): from 2026 the source splits out neither loans receivable (in the investments held to maturity) nor
# goodwill (in the other long-term assets); market/statements.drop_unsplit leaves both lines out
UNSPLIT_SINCE = 2026
LOANS_UNSPLIT = "từ 2026 nguồn không tách riêng khoản cho vay (Thông tư 99, nằm trong đầu tư giữ đến ngày đáo hạn)"
CIP_DROP, CIP_MATERIAL, CIP_COST_SHARE = Decimal("0.50"), Decimal("0.10"), Decimal("0.50")
# Ngoại bảng ngân hàng (owner, 29/11/2026): contingent liabilities growing this many points faster than gross loans, a year apart, once
# they are at least CONTINGENT_SHARE of the loans
CONTINGENT_GAP, CONTINGENT_SHARE = Decimal("0.30"), Decimal("0.05")
# Beneish M-Score (owner, 12/12/2026): Beneish's 1999 eight-variable model, flagged above −1,78 (his cut-off); not evaluated when the "other
# assets" share behind AQI is under 1% of total assets the year before, where AQI would leap (JVC 2013: 43,9)
M_SCORE_CUT, M_AQ_FLOOR = Decimal("-1.78"), Decimal("0.01")
M_WEIGHTS = (("DSRI", Decimal("0.920")), ("GMI", Decimal("0.528")), ("AQI", Decimal("0.404")), ("SGI", Decimal("0.892")), ("DEPI", Decimal("0.115")),
             ("SGAI", Decimal("-0.172")), ("LVGI", Decimal("-0.327")), ("TATA", Decimal("4.679")))
# Tiền lớn không sinh lãi mà vẫn vay (owner, 12/12/2026; JVC 2014/15): cash and equivalents from a tenth of total assets, short-term borrowing
# above half of it, and the year's financial income under 1% of the cash averaged over the year's two ends
IDLE_CASH_SHARE, IDLE_DEBT_SHARE, IDLE_YIELD = Decimal("0.10"), Decimal("0.50"), Decimal("0.01")
CASH_ON_HAND_SHARE = Decimal("0.20")  # Tiền mặt tại quỹ lớn (owner, 12/12/2026): cash on hand above a fifth of cash and equivalents, in the notes
# F-Score Dechow (owner, 12/12/2026): Dechow, Ge, Larson & Sloan (2011) model 1, the predicted probability of a material misstatement over its
# unconditional 0,37%; their levels above 1, 1,85 and 2,45; flagged above 1,85. Issuance counts shares only: VNDirect does not split long-term
# borrowing from rolled short-term loans, which nearly every company draws
DECHOW_CUT, DECHOW_BASE = Decimal("1.85"), Decimal("0.0037")
DECHOW_LEVELS = ((Decimal("2.45"), "cao"), (Decimal("1.85"), "đáng kể"), (Decimal(1), "cao hơn bình thường"))
DECHOW_LINES = ("current_assets", "cash", "st_investments", "lt_investments", "total_assets", "current_liabilities", "long_liabilities", "st_debt",
                "lt_debt", "receivables", "inventory", "ppe_net", "revenue", "profit", "issue_cash")
M_LINES = ("revenue", "gross_profit", "selling", "admin", "profit", "cfo", "total_assets", "current_assets", "current_liabilities", "long_liabilities",
           "ar_customers", "ppe_net", "lt_investments", "depreciation")
BN = Decimal(1_000_000_000)
# Sector context shown with the signs, where a sign is usual for the business rather than a warning by itself.
NOTES = {"Bất động sản": "Bất động sản: chủ đầu tư thường lãi nhưng dòng tiền kinh doanh âm khi đang đổ tiền vào quỹ đất, dự án (hàng tồn kho); "
                         "đọc dấu hiệu cùng tiến độ bàn giao."}


def _num(x: Decimal, places: int) -> str:
    q = x.quantize(Decimal(1) if places == 0 else Decimal(10) ** -places, ROUND_HALF_UP)
    sign, text = ("−" if q < 0 else ""), format(abs(q), "f")
    whole, _, frac = text.partition(".")
    whole = f"{int(whole):,}".replace(",", ".")
    return sign + whole + ("," + frac if frac else "")


def _bn(x: Decimal) -> str:
    v = x / BN
    return f"{_num(v, 0 if abs(v) >= 100 or v == v.to_integral_value() else 1)} tỷ"


def _pct(x: Decimal, places: int = 1) -> str:
    return f"{_num(x * 100, places)}%"


def _ratio(x: Decimal, places: int = 2) -> str:
    return _num(x, places)


def _versus(fmt, a: Decimal, b: Decimal) -> tuple[str, str]:
    """Both values in the format, with one more decimal when they would otherwise read the same."""
    return (fmt(a), fmt(b)) if fmt(a) != fmt(b) or a == b else (fmt(a, 2 if fmt is _pct else 3), fmt(b, 2 if fmt is _pct else 3))


def _compare(fmt, a: Decimal, b: Decimal, unit: str, y: int) -> str:
    now, before = _versus(fmt, a, b)
    return f"{now}{unit} so với {before}{unit} năm {y - 1}"


def _lines(record: dict) -> dict[int, dict[str, Decimal]]:
    out = {}
    for y, figures in (record.get("annual") or {}).items():
        out[int(y)] = {k: Decimal(v) for k, v in figures.items() if v is not None}
    return out


def _level(score: int, evaluated: int, total: int) -> str | None:
    """Piotroski's cut-offs for 9 criteria (level from 7 evaluated; 8–9 strong; 0–2 weak) scaled to `total`: at least 7/9 of the
    criteria evaluated, strong when at most one is missed, weak at no more than 2/9 of them passed."""
    if evaluated < math.ceil(total * MIN_EVALUATED / 9):
        return None
    return "strong" if score >= total - 1 else "weak" if score <= total * 2 // 9 else "medium"


def _criterion(id_: str, label: str, passed: bool | None, detail: str) -> dict:
    return {"id": id_, "label": label, "passed": passed, "detail": detail}


def _missing(id_: str, label: str, years) -> dict:
    return _criterion(id_, label, None, f"Thiếu số liệu năm {', '.join(str(y) for y in sorted(set(years)))}")


def _f_score(a: dict[int, dict[str, Decimal]], share_issues: list[dict] | None, y: int) -> dict:
    cur, prev, prev2 = a.get(y, {}), a.get(y - 1, {}), a.get(y - 2, {})

    def has(row, *keys):
        return all(k in row for k in keys)

    out = []
    roa = cur["profit"] / prev["total_assets"] if has(cur, "profit") and has(prev, "total_assets") and prev["total_assets"] > 0 else None
    roa_prev = prev["profit"] / prev2["total_assets"] if has(prev, "profit") and has(prev2, "total_assets") and prev2["total_assets"] > 0 else None
    out.append(_criterion("roa", "ROA dương", roa > 0, f"ROA {_pct(roa)} (lợi nhuận {_bn(cur['profit'])} / tài sản đầu kỳ {_bn(prev['total_assets'])})")
               if roa is not None else _missing("roa", "ROA dương", [y, y - 1]))
    out.append(_criterion("cfo", "Dòng tiền kinh doanh dương", cur["cfo"] > 0, f"Dòng tiền kinh doanh {_bn(cur['cfo'])}")
               if has(cur, "cfo") else _missing("cfo", "Dòng tiền kinh doanh dương", [y]))
    out.append(_criterion("roa_up", "ROA tăng", roa > roa_prev, f"ROA {_compare(_pct, roa, roa_prev, '', y)}")
               if roa is not None and roa_prev is not None else _missing("roa_up", "ROA tăng", [y, y - 1, y - 2]))
    out.append(_criterion("cash_over_profit", "Dòng tiền kinh doanh lớn hơn lợi nhuận", cur["cfo"] > cur["profit"],
                          f"Dòng tiền kinh doanh {_bn(cur['cfo'])}, lợi nhuận {_bn(cur['profit'])}")
               if has(cur, "cfo", "profit") else _missing("cash_over_profit", "Dòng tiền kinh doanh lớn hơn lợi nhuận", [y]))

    def ratio(row, top, bottom):
        return row[top] / row[bottom] if has(row, top, bottom) and row[bottom] > 0 else None

    lev, lev_prev = ratio(cur, "long_liabilities", "total_assets"), ratio(prev, "long_liabilities", "total_assets")
    out.append(_criterion("leverage_down", "Nợ dài hạn / tổng tài sản giảm", lev < lev_prev, _compare(_pct, lev, lev_prev, "", y))
               if lev is not None and lev_prev is not None else _missing("leverage_down", "Nợ dài hạn / tổng tài sản giảm", [y, y - 1]))
    cr, cr_prev = ratio(cur, "current_assets", "current_liabilities"), ratio(prev, "current_assets", "current_liabilities")
    out.append(_criterion("liquidity_up", "Hệ số thanh toán ngắn hạn tăng", cr > cr_prev, _compare(_ratio, cr, cr_prev, " lần", y))
               if cr is not None and cr_prev is not None else _missing("liquidity_up", "Hệ số thanh toán ngắn hạn tăng", [y, y - 1]))
    label = "Không phát hành cổ phiếu huy động vốn"
    if share_issues is None:
        out.append(_criterion("no_issue", label, None, "Chưa có số liệu phát hành cổ phiếu (chờ lần cập nhật báo cáo sau)"))
    else:
        kinds = {i["kind"] for i in share_issues if i["date"][:4] == str(y)}
        if "raise" in kinds:
            out.append(_criterion("no_issue", label, False, f"Có đợt huy động vốn bằng cổ phiếu năm {y} (quyền mua, riêng lẻ hoặc ESOP)"))
        elif "other" in kinds:
            out.append(_criterion("no_issue", label, None, f"Có đợt phát hành năm {y} không rõ loại"))
        else:
            out.append(_criterion("no_issue", label, True,
                                  f"Không có đợt huy động vốn bằng cổ phiếu năm {y} (cổ phiếu thưởng, cổ tức bằng cổ phiếu không tính)"))
    gm, gm_prev = ratio(cur, "gross_profit", "revenue"), ratio(prev, "gross_profit", "revenue")
    out.append(_criterion("margin_up", "Biên lãi gộp tăng", gm > gm_prev, _compare(_pct, gm, gm_prev, "", y))
               if gm is not None and gm_prev is not None else _missing("margin_up", "Biên lãi gộp tăng", [y, y - 1]))
    turn = cur["revenue"] / prev["total_assets"] if has(cur, "revenue") and has(prev, "total_assets") and prev["total_assets"] > 0 else None
    turn_prev = prev["revenue"] / prev2["total_assets"] if has(prev, "revenue") and has(prev2, "total_assets") and prev2["total_assets"] > 0 else None
    out.append(_criterion("turnover_up", "Vòng quay tài sản tăng", turn > turn_prev, _compare(_ratio, turn, turn_prev, " vòng", y))
               if turn is not None and turn_prev is not None else _missing("turnover_up", "Vòng quay tài sản tăng", [y, y - 1, y - 2]))

    evaluated = [c for c in out if c["passed"] is not None]
    score = sum(1 for c in evaluated if c["passed"])
    level = _level(score, len(evaluated), len(out))
    return {"kind": "f_score", "title": "F-Score", "year": str(y), "score": score, "evaluated": len(evaluated), "level": level, "criteria": out}


def _signs(a: dict[int, dict[str, Decimal]], y: int) -> list[dict]:
    last3 = [yr for yr in (y - 2, y - 1, y) if "profit" in a.get(yr, {}) and "cfo" in a.get(yr, {})]
    signs = []
    label = "Lãi nhưng dòng tiền kinh doanh âm"
    if len(last3) < 3:
        signs.append({"id": "profit_without_cash", "label": label, "flag": None, "detail": "Cần lợi nhuận và dòng tiền kinh doanh của 3 năm gần nhất"})
    else:
        hits = [yr for yr in last3 if a[yr]["profit"] > 0 and a[yr]["cfo"] < 0]
        signs.append({"id": "profit_without_cash", "label": label, "flag": len(hits) >= 2, "rule": "ít nhất 2 trong 3 năm gần nhất",
                      "detail": " · ".join(f"{yr}: lãi {_bn(a[yr]['profit'])}, dòng tiền KD {_bn(a[yr]['cfo'])}" for yr in last3)})
    cur, prev = a.get(y, {}), a.get(y - 1, {})
    label = "Phải thu tăng nhanh hơn doanh thu"
    if all(k in r and r[k] > 0 for r in (cur, prev) for k in ("receivables", "revenue")):
        rec, rev = cur["receivables"] / prev["receivables"] - 1, cur["revenue"] / prev["revenue"] - 1
        signs.append({"id": "receivables_outpace_revenue", "label": label, "flag": rec - rev >= RECEIVABLES_GAP,
                      "rule": f"năm gần nhất, phải thu tăng nhanh hơn doanh thu từ {_num(RECEIVABLES_GAP * 100, 0)} điểm % trở lên",
                      "detail": f"Năm {y}: phải thu {'+' if rec >= 0 else ''}{_pct(rec)}, doanh thu {'+' if rev >= 0 else ''}{_pct(rev)}"})
    else:
        signs.append({"id": "receivables_outpace_revenue", "label": label, "flag": None, "detail": f"Thiếu phải thu hoặc doanh thu năm {y - 1}–{y}"})
    label = "Lợi nhuận dồn tích lớn"
    if len(last3) == 3 and cur.get("total_assets", 0) > 0:
        accrued = sum(a[yr]["profit"] - a[yr]["cfo"] for yr in last3)
        share = accrued / cur["total_assets"]
        signs.append({"id": "accruals", "label": label, "flag": share > ACCRUAL_SHARE,
                      "rule": f"tổng (lợi nhuận − dòng tiền KD) 3 năm lớn hơn {_num(ACCRUAL_SHARE * 100, 0)}% tổng tài sản",
                      "detail": f"{last3[0]}–{y}: {_bn(accrued)}, bằng {_pct(share)} tổng tài sản {_bn(cur['total_assets'])}"})
    else:
        signs.append({"id": "accruals", "label": label, "flag": None, "detail": "Cần lợi nhuận, dòng tiền kinh doanh 3 năm và tổng tài sản năm gần nhất"})
    # Lãi đến từ kinh doanh cốt lõi hay từ tiền gửi: a large net financial income (deposit interest, exchange gains, dividends) props up the
    # profit; a reading to look into, as the warning signs above
    label = "Lợi nhuận phụ thuộc thu nhập tài chính"
    if all(k in cur for k in ("fin_income", "fin_expense", "pbt")):
        income, expense, pbt = cur["fin_income"], cur["fin_expense"], cur["pbt"]
        net = income - expense
        if pbt <= 0:
            signs.append({"id": "financial_profit", "label": label, "flag": None,
                          "detail": f"Năm {y}: lỗ trước thuế {_bn(pbt)}, lãi tài chính ròng {_bn(net)}; tỷ trọng không có nghĩa khi lỗ"})
        else:
            share = net / pbt
            signs.append({"id": "financial_profit", "label": label, "flag": share >= FIN_PROFIT_SHARE,
                          "rule": f"lãi tài chính ròng từ {_num(FIN_PROFIT_SHARE * 100, 0)}% lợi nhuận trước thuế (doanh thu tài chính gồm lãi tiền gửi, lãi tỷ giá, cổ tức)",
                          "detail": f"Năm {y}: lãi tài chính ròng {_bn(net)} (doanh thu tài chính {_bn(income)} − chi phí tài chính {_bn(expense)}), "
                                    f"bằng {_pct(share)} lợi nhuận trước thuế {_bn(pbt)}"})
    else:
        signs.append({"id": "financial_profit", "label": label, "flag": None,
                      "detail": f"Thiếu doanh thu tài chính, chi phí tài chính hoặc lợi nhuận trước thuế năm {y} (có sau lần cập nhật báo cáo tới)"})
    signs.append(_one_off_sign(a, y))
    # Phải thu khác: money out with no sale behind it (advances to others, deposits, lending in all but name); large or doubling, it asks
    # who owes it and why, in the notes (related parties above all)
    label = "Phải thu khác lớn"
    # Loans are counted in both years, so a company moving one into the other never reads as a jump (a year's loan lines missing count as none
    # of it). From 2026 the source does not split loans out: the other receivables alone are compared in both years, and the label is not
    # called off when last year's loans, had they stayed, would have kept it on
    loans = lambda row: row.get("st_loans_receivable", Decimal(0)) + row.get("lt_loans_receivable", Decimal(0))  # noqa: E731
    if all(k in cur for k in ("other_receivables", "other_receivables_lt", "total_assets")) and cur["total_assets"] > 0:
        st, lt = cur["other_receivables"], cur["other_receivables_lt"]
        unsplit = y >= UNSPLIT_SINCE and not any(k in cur for k in ("st_loans_receivable", "lt_loans_receivable"))
        lent_before = loans(prev)
        if unsplit:
            loans = lambda row: Decimal(0)  # noqa: E731
        other = st + lt + loans(cur)
        share = other / cur["total_assets"]
        before = prev["other_receivables"] + prev["other_receivables_lt"] + loans(prev) \
            if all(k in prev for k in ("other_receivables", "other_receivables_lt")) else None
        material = before is not None and prev.get("total_assets", Decimal(0)) > 0 and before >= OTHER_RECEIVABLES_FLOOR * prev["total_assets"]
        with_loans = loans(cur) > 0 or loans(prev) > 0
        name = "phải thu khác và cho vay" if with_loans else "phải thu khác"
        parts = f"phải thu khác ngắn hạn {_bn(st)}, dài hạn {_bn(lt)}" + (f", cho vay {_bn(loans(cur))}" if loans(cur) > 0 else "") \
            if with_loans else f"ngắn hạn {_bn(st)}, dài hạn {_bn(lt)}"
        then = (f"; so với {_bn(before)} năm {y - 1}" + (f" (gồm {_bn(loans(prev))} cho vay)" if loans(prev) > 0 else "")) if before is not None else ""
        flag, tail = share >= OTHER_RECEIVABLES_SHARE or (material and other >= 2 * before), ""
        if unsplit:
            tail = f"; {LOANS_UNSPLIT}, nên chưa tính vào đây" + (f"; năm {y - 1} cho vay {_bn(lent_before)}" if lent_before > 0 else "")
            stayed = (other + lent_before) / cur["total_assets"]
            then_share = (before + lent_before) / prev["total_assets"] if before is not None and prev.get("total_assets", Decimal(0)) > 0 else Decimal(0)
            if not flag and lent_before > 0 and max(stayed, then_share) >= OTHER_RECEIVABLES_SHARE:
                flag, tail = None, tail + ": chưa đánh giá được"
        signs.append({"id": "other_receivables", "label": label, "flag": flag,
                      "rule": f"phải thu khác và phải thu về cho vay (ngắn và dài hạn; từ 2026 chỉ phải thu khác, vì nguồn không tách riêng cho vay) từ "
                              f"{_num(OTHER_RECEIVABLES_SHARE * 100, 0)}% tổng tài sản, hoặc gấp đôi năm trước khi năm trước đã từ "
                              f"{_num(OTHER_RECEIVABLES_FLOOR * 100, 0)}% tổng tài sản",
                      "detail": f"Năm {y}: {name} {_bn(other)} ({parts}), bằng {_pct(share)} tổng tài sản {_bn(cur['total_assets'])}{then}{tail}"})
    else:
        signs.append({"id": "other_receivables", "label": label, "flag": None,
                      "detail": f"Thiếu phải thu khác hoặc tổng tài sản năm {y} (có sau lần cập nhật báo cáo tới)"})
    # Lợi nhuận giấy: interest and dividends booked as financial income but not received in cash (a lender to related parties books
    # interest it does not collect); financial income also holds exchange gains and gains on selling investments, cashed on other lines
    label = "Thu nhập tài chính chưa thu được tiền"
    if all(k in cur for k in ("fin_income", "interest_received", "pbt")):
        signs.append(_paper_sign(cur, prev, y, label))
    else:
        signs.append({"id": "paper_income", "label": label, "flag": None,
                      "detail": f"Thiếu doanh thu tài chính, tiền thu lãi và cổ tức hoặc lợi nhuận trước thuế năm {y} (có sau lần cập nhật báo cáo tới)"})
    # Trả trước cho người bán: paid back in goods or services, never in money; large or doubling, it asks to whom and what was delivered
    label = "Trả trước người bán lớn"
    if "prepay_suppliers" in cur and cur.get("total_assets", Decimal(0)) > 0:
        now = cur["prepay_suppliers"]
        share = now / cur["total_assets"]
        before = prev.get("prepay_suppliers")
        material = before is not None and prev.get("total_assets", Decimal(0)) > 0 and before >= OTHER_RECEIVABLES_FLOOR * prev["total_assets"]
        signs.append({"id": "prepay_suppliers", "label": label, "flag": share >= OTHER_RECEIVABLES_SHARE or (material and now >= 2 * before),
                      "rule": f"trả trước cho người bán (ngắn hạn) từ {_num(OTHER_RECEIVABLES_SHARE * 100, 0)}% tổng tài sản, hoặc gấp đôi năm trước khi "
                              f"năm trước đã từ {_num(OTHER_RECEIVABLES_FLOOR * 100, 0)}% tổng tài sản; khoản này thu hồi bằng hàng hóa, dịch vụ chứ không bằng tiền",
                      "detail": f"Năm {y}: trả trước cho người bán {_bn(now)}, bằng {_pct(share)} tổng tài sản {_bn(cur['total_assets'])}"
                                + (f"; so với {_bn(before)} năm {y - 1}" if before is not None else "")})
    else:
        signs.append({"id": "prepay_suppliers", "label": label, "flag": None,
                      "detail": f"Thiếu trả trước cho người bán hoặc tổng tài sản năm {y} (có sau lần cập nhật báo cáo tới)"})
    signs += _cip_signs(a, y)
    signs.append(_long_assets_sign(a, y))
    signs.append(_prepaid_sign(cur, prev, y))
    signs.append(_goodwill_sign(cur, prev, y))
    signs.append(_cover_sign(cur, prev, y))
    signs.append(_cover_weak_sign(a, y))
    signs += [_equity_outside_sign(cur, prev, y), _accumulated_loss_sign(cur, y), _margin_swing_sign(a, y), _revenue_jump_sign(cur, prev, y), _shift_sign(cur, prev, y), _tax_rate_sign(cur, prev, y),
              _minority_sign(cur, y), _minority_shift_sign(a, y), _deferred_sign(cur, y), _outside_funding_sign(a, y), _supplier_stretch_sign(a, y), _inventory_piling_sign(a, y), _liquidity_falling_sign(a, y), _leverage_rising_sign(a, y), _net_debt_ebitda_sign(a, y), _dividends_over_sign(a, y),
              _dilution_sign(cur, y), _preferred_sign(cur, y), _m_score_sign(a, y), _idle_cash_sign(cur, prev, y),
              _cash_on_hand_sign(cur, prev, y), _dechow_sign(a, y)]
    return signs


def _dechow_parts(r: dict) -> tuple[Decimal, Decimal, Decimal]:
    """Richardson et al.'s working capital, net non-current operating assets and net financial assets of a year end."""
    wc = (r["current_assets"] - r["cash"] - r["st_investments"]) - (r["current_liabilities"] - r["st_debt"])
    nco = (r["total_assets"] - r["current_assets"] - r["lt_investments"]) - (r["long_liabilities"] - r["lt_debt"])
    fin = (r["st_investments"] + r["lt_investments"]) - (r["lt_debt"] + r["st_debt"])
    return wc, nco, fin


def _dechow_sign(a: dict[int, dict[str, Decimal]], y: int) -> dict:
    """Dechow's F-Score of the latest year (model 1: accruals, receivables, inventory, soft assets, cash sales, ROA, issuance); a variable
    that cannot be computed leaves it unevaluated."""
    label = "F-Score (Dechow) cao"
    t, p, q = a.get(y, {}), a.get(y - 1, {}), a.get(y - 2, {})
    if any(k not in r for r in (t, p) for k in DECHOW_LINES) or any(k not in q for k in ("total_assets", "receivables")):
        return {"id": "dechow_f", "label": label, "flag": None,
                "detail": f"Thiếu số liệu năm {y - 2}–{y} để tính F-Score Dechow (có sau lần cập nhật báo cáo tới)"}
    avg, avg_p = (t["total_assets"] + p["total_assets"]) / 2, (p["total_assets"] + q["total_assets"]) / 2
    sales, sales_p = t["revenue"] - (t["receivables"] - p["receivables"]), p["revenue"] - (p["receivables"] - q["receivables"])
    if avg <= 0 or avg_p <= 0 or t["total_assets"] <= 0 or sales_p <= 0:
        return {"id": "dechow_f", "label": label, "flag": None,
                "detail": f"Năm {y - 2}–{y}: tổng tài sản hoặc doanh thu thu tiền năm {y - 1} không dương, không tính được F-Score Dechow"}
    now, before = _dechow_parts(t), _dechow_parts(p)
    rsst = sum((x - z for x, z in zip(now, before)), Decimal(0)) / avg
    rec, inv = (t["receivables"] - p["receivables"]) / avg, (t["inventory"] - p["inventory"]) / avg
    soft = (t["total_assets"] - t["ppe_net"] - t["cash"]) / t["total_assets"]
    cash_sales = sales / sales_p - 1
    roa = t["profit"] / avg - p["profit"] / avg_p
    issued = t["issue_cash"] > 0
    value = (Decimal("-7.893") + Decimal("0.790") * rsst + Decimal("2.518") * rec + Decimal("1.191") * inv + Decimal("1.979") * soft
             + Decimal("0.171") * cash_sales - Decimal("0.932") * roa + (Decimal("1.029") if issued else 0))
    chance = value.exp() / (1 + value.exp())
    f = chance / DECHOW_BASE
    level = next((name for cut, name in DECHOW_LEVELS if f > cut), "bình thường")
    sign_ = lambda x: "+" if x >= 0 else ""  # noqa: E731
    return {"id": "dechow_f", "label": label, "flag": f > DECHOW_CUT,
            "rule": f"F-Score của Dechow (2011, mô hình 1) lớn hơn {_num(DECHOW_CUT, 2)} (mức đáng kể; trên 1 cao hơn bình thường, trên 2,45 cao): xác "
                    "suất sai sót trọng yếu chia cho mức bình thường 0,37%; hệ số ước lượng trên doanh nghiệp Mỹ nên chỉ là dấu hiệu cần đọc kỹ, không kết "
                    "luận gian lận; phát hành chỉ tính cổ phiếu vì nguồn không tách vay dài hạn",
            "value": format(f.quantize(Decimal("0.01"), ROUND_HALF_UP), "f"),
            "detail": f"Năm {y}: F = {_num(f, 2)}, mức {level} (xác suất sai sót trọng yếu {_pct(chance, 2)} so với {_pct(DECHOW_BASE, 2)} bình thường); "
                      f"dồn tích RSST {_num(rsst, 3)} · thay đổi phải thu {_num(rec, 3)} · thay đổi tồn kho {_num(inv, 3)} · tài sản mềm {_pct(soft)} · "
                      f"doanh thu thu tiền {sign_(cash_sales)}{_pct(cash_sales)} · ROA {sign_(roa)}{_num(roa * 100, 1)} điểm % · "
                      + ("có phát hành cổ phiếu" if issued else "không phát hành cổ phiếu")}


def _on_hand(row: dict) -> Decimal | None:
    return row["cash_on_hand"] / row["cash_notes_total"] if "cash_on_hand" in row and row.get("cash_notes_total", Decimal(0)) > 0 else None


def _paper_sign(cur: dict, prev: dict, y: int, label: str) -> dict:
    """Thu nhập tài chính chưa thu được tiền. Cách C (owner, 19/12/2026): a gain on selling investments is cashed as capital returned,
    not as interest, so it leaves the income before the cash is compared (VCG 2025: 3.223 of 3.766 tỷ was the sale of Vinaconex ITC)."""
    income, received, pbt = cur["fin_income"], cur["interest_received"], cur["pbt"]
    if income <= 0:
        return {"id": "paper_income", "label": label, "flag": None, "detail": f"Năm {y}: không có doanh thu tài chính"}
    gain = _one_off_gain(cur)
    sale = min(gain, income) if gain is not None and gain > 0 else Decimal(0)
    if "fin_sale_cap" in cur:  # a gain booked in other income (land handed back, assets sold) never was in financial income (owner, 25/12/2026)
        sale = max(Decimal(0), min(sale, cur["fin_sale_cap"]))
    rest = income - sale
    if rest <= 0:
        return {"id": "paper_income", "label": label, "flag": False, "rule": PAPER_RULE,
                "detail": f"Năm {y}: doanh thu tài chính {_bn(income)}, toàn bộ là lãi bán khoản đầu tư ({_bn(gain)}); không còn lãi, cổ tức "
                          "phải thu tiền"}
    part = received / rest
    material = pbt <= 0 or rest >= PAPER_MATERIAL * pbt
    then = ""
    if all(k in prev for k in ("fin_income", "interest_received")) and prev["fin_income"] > 0:
        then = f"; năm {y - 1}: {_bn(prev['fin_income'])} và {_bn(prev['interest_received'])} ({_pct(prev['interest_received'] / prev['fin_income'])})"
    kept = f", không kể {_bn(sale)} lãi bán khoản đầu tư còn {_bn(rest)};" if sale > 0 else ","
    return {"id": "paper_income", "label": label, "flag": material and part < PAPER_RECEIVED, "rule": PAPER_RULE,
            "detail": f"Năm {y}: doanh thu tài chính {_bn(income)}{kept} tiền thu lãi, cổ tức và lợi nhuận được chia {_bn(received)} "
                      f"({_pct(part)}); lợi nhuận trước thuế {_bn(pbt)}{then}"}


def _one_off_gain(row: dict) -> Decimal | None:
    """The year's gain from investing activities on the indirect cash flow (VNDirect, negative there: taken out of profit), less the
    associates' share and the notes' deposit and loan interest, dividends and bond interest (Vietcap): mostly gains on selling investments,
    subsidiaries and assets. None when a line is missing."""
    taken = _one_off_taken(row)
    if "invest_gain" not in row or taken is None:
        return None
    return -row["invest_gain"] - row.get("associates", Decimal(0)) - taken


def _one_off_taken(row: dict) -> Decimal | None:
    """The notes' deposit and loan interest, dividends and bond interest (Vietcap), else those of the audited statement's own note for a
    year whose Vietcap notes were left out (fin_received_bctc, market/fin_income_notes; owner, 23/12/2026); None when neither."""
    if all(k in row for k in ONE_OFF_NOTES):
        return sum(row[k] for k in ONE_OFF_NOTES)
    return row.get("fin_received_bctc")


def _one_off_sign(a: dict[int, dict[str, Decimal]], y: int) -> dict:
    """Lãi bán khoản đầu tư một lần lớn (owner, 19/12/2026): a year whose profit before tax rests on selling investments, so its EPS and
    P/E do not last; earlier years over the line are named, as a company selling subsidiaries every year (VIC) does it as a business."""
    id_, label = "one_off_investment_gain", "Lãi bán khoản đầu tư một lần lớn"
    cur = a.get(y, {})
    if "invest_gain" not in cur or "pbt" not in cur:
        return {"id": id_, "label": label, "flag": None,
                "detail": f"Thiếu lãi, lỗ từ hoạt động đầu tư hoặc lợi nhuận trước thuế năm {y} (có sau lần cập nhật báo cáo tới)"}
    gain = _one_off_gain(cur)
    if gain is None:
        return {"id": id_, "label": label, "flag": None, "detail": f"Thiếu thuyết minh lãi tiền gửi, cho vay, cổ tức năm {y} (Vietcap)"}
    pbt = cur["pbt"]
    if pbt <= 0:
        return {"id": id_, "label": label, "flag": None,
                "detail": f"Năm {y}: lỗ trước thuế {_bn(pbt)}, phần còn lại của lãi đầu tư {_bn(gain)}; tỷ trọng không có nghĩa khi lỗ"}
    share = gain / pbt
    earlier = []
    for yr in range(y - 4, y):
        row, g = a.get(yr, {}), _one_off_gain(a.get(yr, {}))
        if g is not None and row.get("pbt", Decimal(0)) > 0 and g >= ONE_OFF_SHARE * row["pbt"]:
            earlier.append(f"{yr} ({_pct(g / row['pbt'])})")
    interest = _one_off_taken(cur)
    detail = (f"Năm {y}: lãi từ hoạt động đầu tư trên lưu chuyển tiền tệ {_bn(-cur['invest_gain'])}, trừ lãi công ty liên kết "
              f"{_bn(cur.get('associates', Decimal(0)))} và lãi tiền gửi, cho vay, cổ tức {_bn(interest)} (thuyết minh) còn {_bn(gain)}, bằng "
              f"{_pct(share)} lợi nhuận trước thuế {_bn(pbt)}")
    if earlier:
        detail += f"; các năm trước cũng từ {_num(ONE_OFF_SHARE * 100, 0)}%: " + ", ".join(earlier)
    return {"id": id_, "label": label, "flag": share >= ONE_OFF_SHARE,
            "rule": f"lãi từ hoạt động đầu tư trên lưu chuyển tiền tệ, trừ lãi công ty liên kết và lãi tiền gửi, cho vay, cổ tức (thuyết minh), "
                    f"từ {_num(ONE_OFF_SHARE * 100, 0)}% lợi nhuận trước thuế của năm: phần còn lại chủ yếu là lãi bán khoản đầu tư, thoái vốn "
                    "công ty con, thanh lý tài sản, thường là khoản một lần nên EPS và P/E của năm đó không bền; lặp lại nhiều năm thì có thể là "
                    "cách kinh doanh của mã; đọc thuyết minh doanh thu tài chính và các sự kiện trong năm",
            "detail": detail}


def _cash_on_hand_sign(cur: dict, prev: dict, y: int) -> dict:
    """Cash on hand (in the safe, no bank confirms it) above a fifth of cash and equivalents, from the notes (Vietcap): JVC booked 465 of
    496 tỷ there, cash that was not there."""
    label = "Tiền mặt tại quỹ lớn"
    share = _on_hand(cur)
    if share is None:
        return {"id": "cash_on_hand", "label": label, "flag": None,
                "detail": f"Thiếu thuyết minh tiền (tiền mặt tại quỹ, tiền và tương đương tiền) năm {y} từ Vietcap, hoặc không có tiền"}
    before = _on_hand(prev)
    return {"id": "cash_on_hand", "label": label, "flag": share > CASH_ON_HAND_SHARE,
            "rule": f"tiền mặt tại quỹ hơn {_num(CASH_ON_HAND_SHARE * 100, 0)}% tiền và tương đương tiền (thuyết minh): doanh nghiệp thường giữ tiền ở "
                    "ngân hàng, có bên thứ ba xác nhận; tiền trong két chỉ có biên bản kiểm quỹ",
            "detail": f"Năm {y}: tiền mặt tại quỹ {_bn(cur['cash_on_hand'])}, bằng {_pct(share)} tiền và tương đương tiền {_bn(cur['cash_notes_total'])} "
                      "(thuyết minh)" + (f"; năm {y - 1}: {_pct(before)}" if before is not None else "")}


def _idle_cash_sign(cur: dict, prev: dict, y: int) -> dict:
    """Large cash earning almost nothing while the company still borrows short term: cash that may not be there (JVC's 465 tỷ in its safe);
    financial income also holds exchange gains and dividends, so the interest on the cash is at most that."""
    label = "Tiền lớn không sinh lãi mà vẫn vay"
    if any(k not in cur for k in ("cash", "st_debt", "fin_income", "total_assets")) or "cash" not in prev or cur["total_assets"] <= 0:
        return {"id": "idle_cash", "label": label, "flag": None,
                "detail": f"Thiếu tiền, vay ngắn hạn, doanh thu tài chính hoặc tổng tài sản năm {y - 1}–{y} (có sau lần cập nhật báo cáo tới)"}
    cash, debt, income = cur["cash"], cur["st_debt"], cur["fin_income"]
    average = (cash + prev["cash"]) / 2
    if average <= 0:
        return {"id": "idle_cash", "label": label, "flag": None, "detail": f"Năm {y - 1}–{y}: không có tiền và tương đương tiền"}
    share, earned = cash / cur["total_assets"], income / average
    return {"id": "idle_cash", "label": label,
            "flag": share >= IDLE_CASH_SHARE and debt > IDLE_DEBT_SHARE * cash and earned < IDLE_YIELD,
            "rule": f"tiền và tương đương tiền từ {_num(IDLE_CASH_SHARE * 100, 0)}% tổng tài sản, vay ngắn hạn hơn {_num(IDLE_DEBT_SHARE * 100, 0)}% số tiền đó, "
                    f"mà doanh thu tài chính cả năm dưới {_num(IDLE_YIELD * 100, 0)}% tiền bình quân: tiền nhiều mà không gửi lấy lãi, vẫn đi vay; đọc "
                    "thuyết minh tiền (tiền mặt tại quỹ, tiền gửi ngân hàng)",
            "detail": f"Năm {y}: tiền và tương đương tiền {_bn(cash)} ({_pct(share)} tổng tài sản), bình quân đầu và cuối năm {_bn(average)}; doanh thu "
                      f"tài chính {_bn(income)}, bằng {_pct(earned, 2)} tiền bình quân; vay ngắn hạn {_bn(debt)}"}


def _m_score(cur: dict, prev: dict, y: int) -> tuple[Decimal | None, dict, str | None, str | None]:
    """Beneish's M-Score of year y against y − 1: (M, the eight indices, None, None), or (None, {}, the full reason, a short reason) when
    it cannot be computed; an index that cannot be computed leaves the score unevaluated, never set to 1."""
    lacking = [k for k in M_LINES if k not in cur or k not in prev]
    if lacking:
        return None, {}, f"Thiếu số liệu năm {y - 1}–{y} để tính M-Score (có sau lần cập nhật báo cáo tới)", "thiếu số liệu"
    # a negative depreciation line is a source error, not depreciation (owner, 13/12/2026: KDH 2022–2023 on VNDirect gave DEPI 14,38)
    negative = next(((yr, r["depreciation"]) for yr, r in ((y - 1, prev), (y, cur)) if r["depreciation"] < 0), None)
    if negative:
        return (None, {}, f"Năm {negative[0]}: khấu hao trên lưu chuyển tiền tệ âm (−{_bn(-negative[1])}), không tính được M-Score; khấu hao "
                          "không thể âm, thường là lỗi nguồn", "khấu hao âm")

    def costs(r):
        return abs(r["selling"]) + abs(r["admin"])

    def aq(r):
        return 1 - (r["current_assets"] + r["ppe_net"] + r["lt_investments"]) / r["total_assets"]

    def dep_rate(r):
        return r["depreciation"] / (r["depreciation"] + r["ppe_net"])
    bad = [why for why, ok in (
        ("doanh thu", cur["revenue"] > 0 and prev["revenue"] > 0), ("tổng tài sản", cur["total_assets"] > 0 and prev["total_assets"] > 0),
        (f"phải thu khách hàng năm {y - 1}", prev["ar_customers"] > 0), ("lãi gộp", cur["gross_profit"] > 0 and prev["gross_profit"] > 0),
        ("chi phí bán hàng và quản lý", costs(cur) > 0 and costs(prev) > 0),
        ("khấu hao và TSCĐ hữu hình", cur["depreciation"] + cur["ppe_net"] > 0 and prev["depreciation"] + prev["ppe_net"] > 0 and cur["depreciation"] != 0),
    ) if not ok]
    if bad:
        return None, {}, f"Năm {y - 1}–{y}: {', '.join(bad)} không dương, không tính được M-Score", f"{', '.join(bad)} không dương"
    if aq(prev) < M_AQ_FLOOR:
        return (None, {}, f"Năm {y - 1}: tài sản ngoài TSNH, TSCĐ hữu hình và đầu tư dài hạn chỉ {_pct(aq(prev))} tổng tài sản, dưới "
                          f"{_num(M_AQ_FLOOR * 100, 0)}%: AQI không có nghĩa, không tính M-Score", "AQI không có nghĩa")
    sales = lambda r: r["revenue"]  # noqa: E731
    lev = lambda r: (r["current_liabilities"] + r["long_liabilities"]) / r["total_assets"]  # noqa: E731
    index = {
        "DSRI": (cur["ar_customers"] / sales(cur)) / (prev["ar_customers"] / sales(prev)),
        "GMI": (prev["gross_profit"] / sales(prev)) / (cur["gross_profit"] / sales(cur)),
        "AQI": aq(cur) / aq(prev),
        "SGI": sales(cur) / sales(prev),
        "DEPI": dep_rate(prev) / dep_rate(cur),
        "SGAI": (costs(cur) / sales(cur)) / (costs(prev) / sales(prev)),
        "LVGI": lev(cur) / lev(prev),
        "TATA": (cur["profit"] - cur["cfo"]) / cur["total_assets"],
    }
    return Decimal("-4.84") + sum((w * index[k] for k, w in M_WEIGHTS), Decimal(0)), index, None, None


M_NEUTRAL = Decimal("-4.84") + sum((w for k, w in M_WEIGHTS if k != "TATA"), Decimal(0))  # every index at 1, no accruals: −2,48


def _m_driver(index: dict) -> tuple[str, Decimal] | None:
    """The index that pushed M up most from the neutral score (every ratio index at 1, TATA at 0), and by how much; none pushing up, None."""
    push = {k: w * (index[k] - (0 if k == "TATA" else 1)) for k, w in M_WEIGHTS}
    k = max(push, key=lambda key: push[key])
    return (k, push[k]) if push[k] > 0 else None


M_YEARS, M_YEARS_HITS = 5, 2  # M-Score theo 5 năm (owner, 13/12/2026): over the cut-off in this many of the last M_YEARS years


def _m_score_sign(a: dict[int, dict[str, Decimal]], y: int) -> dict:
    """Beneish's M-Score in one line (Gộp M-Score, owner, 13/12/2026): on from two of the last five years over the cut-off (Behind the
    Numbers buổi 3, mục 4.3: one year over can be a shock such as Covid); the detail gives the latest year's eight indices and the index
    that pushed it up most, then each of the five years. Off only when the years that could not be scored could not change that. The
    value stays the latest year's score, for the thesis indicator and the quarter alerts."""
    label = "M-Score (Beneish) cao"
    m, index, why, _ = _m_score(a.get(y, {}), a.get(y - 1, {}), y)
    order = ("DSRI", "GMI", "AQI", "SGI", "DEPI", "SGAI", "LVGI", "TATA")
    if m is None:
        latest = why
    else:
        driver = _m_driver(index)
        latest = (f"Năm {y}: M = {_num(m, 2)} (" + " · ".join(f"{k} {_num(index[k], 2)}" for k in order) + ")"
                  + (f"; đẩy M lên nhiều nhất: {driver[0]} (+{_num(driver[1], 2)} điểm so với mức trung tính {_num(M_NEUTRAL, 2)})" if driver else ""))
    rows, hits, missing = [], 0, 0
    for t in range(y - M_YEARS + 1, y + 1):
        mt, it, _, short = _m_score(a.get(t, {}), a.get(t - 1, {}), t)
        if mt is None:
            missing += 1
            rows.append(f"{t}: không tính được ({short})")
            continue
        over = mt > M_SCORE_CUT
        hits += over
        driver = _m_driver(it) if over else None
        rows.append(f"{t}: {_num(mt, 2)}" + (f" (vượt{', ' + driver[0] if driver else ''})" if over else ""))
    scored = M_YEARS - missing
    tally = (f"{hits} trong {M_YEARS} năm vượt {_num(M_SCORE_CUT, 2)}" if not missing else
             f"{hits} trong {scored} năm tính được vượt {_num(M_SCORE_CUT, 2)}, {missing} năm không tính được")
    flag = True if hits >= M_YEARS_HITS else False if hits + missing < M_YEARS_HITS else None
    out = {"id": "m_score", "label": label, "flag": flag,
           "rule": f"M-Score của Beneish (8 chỉ số, mỗi năm so với năm trước nó) lớn hơn {_num(M_SCORE_CUT, 2)} từ {M_YEARS_HITS} trong {M_YEARS} năm "
                   "gần nhất: một năm vượt có thể do cú sốc (doanh thu sụt đột ngột), nhiều năm vượt mới đáng đọc kỹ (phải thu, biên gộp, tài sản "
                   "khác, tăng trưởng, khấu hao, chi phí, đòn bẩy, dồn tích); chỉ số ghi cạnh năm vượt là chỉ số đẩy M lên nhiều nhất so với mức "
                   "trung tính, cho biết nên đọc thuyết minh nào; hệ số ước lượng trên doanh nghiệp Mỹ nên chỉ là dấu hiệu cần đọc kỹ, không kết "
                   "luận gian lận; nợ dài hạn dùng thay vay dài hạn vì nguồn không tách",
           "detail": f"{latest}. 5 năm: " + " · ".join(rows) + f"; {tally}"}
    if m is not None:
        out["value"] = format(m.quantize(Decimal("0.01"), ROUND_HALF_UP), "f")
    return out


def _dilution_sign(cur: dict, y: int) -> dict:
    """Convertible bonds or a conversion option in equity at the year's end: shares may be issued, so the same profit spreads over more."""
    label = "Có thể bị pha loãng"
    if "convertible_bonds" not in cur and "conversion_option" not in cur:
        return {"id": "dilution_risk", "label": label, "flag": None, "detail": f"Thiếu dòng trái phiếu chuyển đổi năm {y} (có sau lần cập nhật báo cáo tới)"}
    bonds, option = cur.get("convertible_bonds", Decimal(0)), cur.get("conversion_option", Decimal(0))
    return {"id": "dilution_risk", "label": label, "flag": bonds > 0 or option > 0,
            "rule": "có trái phiếu chuyển đổi hoặc quyền chọn chuyển đổi trái phiếu: khi chuyển đổi, số cổ phiếu tăng và EPS giảm với cùng lợi nhuận; đọc "
                    "thuyết minh trái phiếu và EPS suy giảm, có thể ghi số cổ phiếu dự kiến ở Thuyết minh nhập tay",
            "detail": f"Năm {y}: trái phiếu chuyển đổi {_bn(bonds)}; quyền chọn chuyển đổi trái phiếu {_bn(option)}"}


def _preferred_sign(cur: dict, y: int) -> dict:
    """Cổ phiếu ưu đãi trong vốn chủ (CGBA buổi 5, owner 18/12/2026; SBT – BHS): preferred shares with a fixed dividend and a buyback are a
    debt in all but name, so the notes tell whether those inside equity carry either."""
    label = "Cổ phiếu ưu đãi trong vốn chủ"
    if "preferred_equity" not in cur:
        return {"id": "preferred_equity", "label": label, "flag": None, "detail": f"Thiếu dòng cổ phiếu ưu đãi năm {y} (có sau lần cập nhật báo cáo tới)"}
    held, owed = cur["preferred_equity"], cur.get("redeemable_preferred", Decimal(0))
    return {"id": "preferred_equity", "label": label, "flag": held > 0,
            "rule": "có cổ phiếu ưu đãi trong vốn chủ: nếu kèm cổ tức cố định bất kể lãi lỗ và cam kết mua lại sau một thời hạn thì bản chất là "
                    "nợ vay (cổ tức là lãi, mua lại là trả gốc) chứ không phải vốn cổ phần; đọc thuyết minh vốn chủ sở hữu về điều khoản",
            "detail": f"Năm {y}: cổ phiếu ưu đãi trong vốn chủ {_bn(held)}; cổ phiếu ưu đãi ghi là nợ phải trả {_bn(owed)}"}


def _minority_sign(cur: dict, y: int) -> dict:
    """Bài Báo cáo kết quả kinh doanh (owner, 22/12/2026): the parent's profit is what its shareholders own; a consolidated profit a fifth or
    more of which goes to the subsidiaries' other shareholders looks better than theirs."""
    label = "Lãi hợp nhất chảy nhiều cho cổ đông thiểu số"
    if "profit" not in cur or "minority_profit" not in cur:
        return {"id": "minority_profit", "label": label, "flag": None,
                "detail": f"Thiếu LNST hợp nhất hoặc phần của cổ đông không kiểm soát năm {y} (có sau lần cập nhật báo cáo tới)"}
    if cur["profit"] <= 0:
        return {"id": "minority_profit", "label": label, "flag": None, "detail": f"Năm {y}: LNST hợp nhất {_bn(cur['profit'])}; tỷ trọng không có nghĩa khi lỗ"}
    share = cur["minority_profit"] / cur["profit"]
    parent = f"; LNST công ty mẹ {_bn(cur['profit'] - cur['minority_profit'])}"
    return {"id": "minority_profit", "label": label, "flag": share >= MINORITY_SHARE,
            "rule": f"từ {_num(MINORITY_SHARE * 100, 0)}% LNST hợp nhất thuộc cổ đông không kiểm soát: lãi của cổ đông công ty mẹ (căn cứ EPS) thấp hơn "
                    "con số hợp nhất; xem công ty con nào lãi nhiều mà công ty mẹ sở hữu ít",
            "detail": f"Năm {y}: LNST hợp nhất {_bn(cur['profit'])}, trong đó cổ đông không kiểm soát {_bn(cur['minority_profit'])} ({_pct(share)}){parent}"}


def _minority_share(row: dict) -> Decimal | None:
    return row["minority_profit"] / row["profit"] if "minority_profit" in row and row.get("profit", Decimal(0)) > 0 else None


def _minority_shift_sign(a: dict[int, dict[str, Decimal]], y: int) -> dict:
    """The share of the consolidated profit to non-controlling shareholders up ten points or more on three years before, whatever its level:
    the profit moving to subsidiaries the parent owns less of (owner, 22/12/2026; read on the store: one from about 2% to 36% in a year)."""
    label = "Lãi dịch dần sang cổ đông thiểu số"
    now, then = _minority_share(a.get(y, {})), _minority_share(a.get(y - 3, {}))
    if now is None or then is None:
        return {"id": "minority_profit_shift", "label": label, "flag": None,
                "detail": f"Cần LNST hợp nhất dương và phần của cổ đông không kiểm soát năm {y - 3} và {y} (có sau lần cập nhật báo cáo tới)"}
    rise = now - then
    return {"id": "minority_profit_shift", "label": label, "flag": rise >= MINORITY_SHIFT,
            "rule": f"tỷ trọng LNST hợp nhất thuộc cổ đông không kiểm soát tăng từ {_num(MINORITY_SHIFT * 100, 0)} điểm % so với 3 năm trước: lãi dịch "
                    "sang công ty con mà công ty mẹ sở hữu ít; xem thuyết minh công ty con (tỷ lệ sở hữu, lợi nhuận từng công ty)",
            "detail": f"Năm {y}: {_pct(now)} LNST hợp nhất thuộc cổ đông không kiểm soát; năm {y - 3}: {_pct(then)} (tăng {_num(rise * 100, 1)} điểm)"}


def _outside_funding_sign(a: dict[int, dict[str, Decimal]], y: int) -> dict:
    """Bài Báo cáo lưu chuyển tiền tệ (owner, 22/12/2026): operations not paying for the investing (CFO + CFI below nought) and borrowing or
    issuing filling the gap (CFF above nought), each of the three latest years: a need to keep raising money."""
    label = "Sống nhờ tài trợ bên ngoài"
    years = [y - 2, y - 1, y]
    if any(k not in a.get(yr, {}) for yr in years for k in ("cfo", "cfi", "cff")):
        return {"id": "outside_funding", "label": label, "flag": None,
                "detail": f"Cần dòng tiền kinh doanh, đầu tư và tài chính {y - 2}–{y} (có sau lần cập nhật báo cáo tới)"}
    hits = [yr for yr in years if a[yr]["cfo"] + a[yr]["cfi"] < 0 and a[yr]["cff"] > 0]
    return {"id": "outside_funding", "label": label, "flag": len(hits) == 3,
            "rule": "cả 3 năm gần nhất dòng tiền kinh doanh không đủ cho đầu tư (CFO + CFI âm) và vay, phát hành bù vào (CFF dương): "
                    "phải huy động liên tục, dễ là động cơ làm đẹp số; đọc thuyết minh vay và kế hoạch phát hành",
            "detail": " · ".join(f"{yr}: CFO {_bn(a[yr]['cfo'])}, CFI {_bn(a[yr]['cfi'])}, CFF {_bn(a[yr]['cff'])}" for yr in years)}


STRETCH_DAYS = Decimal(30)  # Kéo dài trả người bán khi thiếu tiền (owner, 22/12/2026)


def _payable_days(a: dict[int, dict[str, Decimal]], y: int) -> Decimal | None:
    """Days payable of year y: short-term trade payables averaged over the year's end and the year before's, over cost of sales, 365 days."""
    cur, prev = a.get(y, {}), a.get(y - 1, {})
    if any(k not in r for r, k in ((cur, "cogs"), (cur, "payables_st"), (prev, "payables_st"))) or abs(cur["cogs"]) <= 0:
        return None
    return (cur["payables_st"] + prev["payables_st"]) / 2 / abs(cur["cogs"]) * 365


def _supplier_stretch_sign(a: dict[int, dict[str, Decimal]], y: int) -> dict:
    """Bài Vòng quay tài sản và chu kỳ tạo tiền (owner, 22/12/2026), the bad side of days payable: suppliers paid much later than a year
    before in a year when operations brought no cash and cash with short-term investments falls short of short-term borrowings."""
    label = "Kéo dài trả người bán khi thiếu tiền"
    now, then = _payable_days(a, y), _payable_days(a, y - 1)
    cur = a.get(y, {})
    if now is None or then is None:
        return {"id": "supplier_stretch", "label": label, "flag": None,
                "detail": f"Cần giá vốn và phải trả người bán ngắn hạn {y - 2}–{y} (có sau lần cập nhật báo cáo tới)"}
    if any(k not in cur for k in ("cfo", "cash", "st_debt")):
        return {"id": "supplier_stretch", "label": label, "flag": None,
                "detail": f"Thiếu dòng tiền kinh doanh, tiền hoặc vay ngắn hạn năm {y} (có sau lần cập nhật báo cáo tới)"}
    liquid = cur["cash"] + cur.get("st_investments", Decimal(0))
    short = cur["cfo"] < 0 and liquid < cur["st_debt"]
    return {"id": "supplier_stretch", "label": label, "flag": now - then >= STRETCH_DAYS and short,
            "rule": f"số ngày trả người bán tăng từ {_num(STRETCH_DAYS, 0)} ngày so với năm trước trong năm dòng tiền kinh doanh âm và tiền cùng "
                    "đầu tư ngắn hạn dưới vay ngắn hạn: kéo dài trả nợ vì cạn tiền chứ không phải nhờ thế mạnh đàm phán; đọc thuyết minh phải "
                    "trả người bán quá hạn và vay đến hạn",
            "detail": f"Năm {y}: số ngày trả người bán {_num(now, 0)} ngày (năm {y - 1}: {_num(then, 0)} ngày, "
                      f"{'tăng' if now >= then else 'giảm'} {_num(abs(now - then), 0)} ngày); dòng tiền kinh doanh {_bn(cur['cfo'])}; "
                      f"tiền và đầu tư ngắn hạn {_bn(liquid)} {'dưới' if liquid < cur['st_debt'] else 'không dưới'} vay ngắn hạn {_bn(cur['st_debt'])}{_loans_note(y)}"}


LIQUIDITY_YEARS, LIQUIDITY_MIN = 3, 2  # Khả năng thanh toán giảm 3 năm liền (owner, 22/12/2026)


def _liquidity_falling_sign(a: dict[int, dict[str, Decimal]], y: int) -> dict:
    """Bài Chỉ số thanh khoản HPG (owner, 22/12/2026): the lesson reads the liquidity ratios as a time series; at least LIQUIDITY_MIN of
    hiện hành, nhanh, tức thời falling in each of the last LIQUIDITY_YEARS years is a sign. A ratio without its lines does not fall."""
    id_, label = "liquidity_falling", "Khả năng thanh toán giảm 3 năm liền"
    years = list(range(y - LIQUIDITY_YEARS, y + 1))
    rows = [a.get(t, {}) for t in years]
    if not all("current_assets" in r and r.get("current_liabilities", 0) > 0 for r in rows):
        return {"id": id_, "label": label, "flag": None, "detail": f"Cần tài sản ngắn hạn và nợ ngắn hạn {years[0]}–{y}"}
    series = {"hiện hành": [r["current_assets"] / r["current_liabilities"] for r in rows],
              "nhanh": [(r["current_assets"] - r["inventory"]) / r["current_liabilities"] if "inventory" in r else None for r in rows],
              "tức thời": [(r["cash"] + r["st_investments"]) / r["current_liabilities"] if "cash" in r and "st_investments" in r else None
                           for r in rows]}
    falling = [n for n, s in series.items() if None not in s and all(b < a_ for a_, b in zip(s, s[1:]))]
    shown = "; ".join(("thanh toán " if n == "hiện hành" else "") + f"{n} " + " → ".join(_ratio(v) for v in s)
                      for n, s in series.items() if None not in s)
    return {"id": id_, "label": label, "flag": len(falling) >= LIQUIDITY_MIN,
            "rule": f"ít nhất hai trong ba hệ số thanh toán hiện hành, nhanh, tức thời (tiền + đầu tư ngắn hạn) cùng giảm cả {LIQUIDITY_YEARS} năm "
                    "gần nhất: khả năng trả nợ ngắn hạn yếu dần, áp lực vay mới hoặc giãn nợ; đọc thuyết minh vay và kế hoạch đầu tư",
            "detail": f"Năm {years[0]}–{y}: {shown}" + (f"; giảm cả {LIQUIDITY_YEARS} năm: {', '.join(falling)}" if falling else "") + _loans_note(y)}


LEVERAGE_YEARS = 3  # Đòn bẩy ròng tăng 3 năm liền (owner, 23/12/2026)


def _leverage_rising_sign(a: dict[int, dict[str, Decimal]], y: int) -> dict:
    """Bài Chỉ số cấu trúc vốn HPG (owner, 23/12/2026): net borrowings (interest-bearing debt less cash and short-term investments) over
    total equity up in each of the last LEVERAGE_YEARS years and above nought at the end: the company leans more on borrowing each year."""
    id_, label = "leverage_rising", "Đòn bẩy ròng tăng 3 năm liền"
    years = list(range(y - LEVERAGE_YEARS, y + 1))
    rows = [a.get(t, {}) for t in years]
    if not all(all(k in r for k in ("st_debt", "lt_debt", "cash", "st_investments")) and r.get("equity", 0) > 0 for r in rows):
        return {"id": id_, "label": label, "flag": None, "detail": f"Cần vay, tiền, đầu tư tài chính ngắn hạn và vốn chủ dương {years[0]}–{y}"}
    debt = [r["st_debt"] + r["lt_debt"] + r.get("convertible_bonds", Decimal(0)) + r.get("redeemable_preferred", Decimal(0)) for r in rows]
    net = [(d - r["cash"] - r["st_investments"]) / r["equity"] for d, r in zip(debt, rows)]
    return {"id": id_, "label": label, "flag": all(b > a_ for a_, b in zip(net, net[1:])) and net[-1] > 0,
            "rule": f"nợ vay ròng (nợ chịu lãi − tiền − đầu tư tài chính ngắn hạn) ÷ vốn chủ tăng cả {LEVERAGE_YEARS} năm gần nhất và năm cuối "
                    "còn dương: doanh nghiệp dựa vào vay ngày càng nhiều; đọc kế hoạch đầu tư, khả năng trả lãi và nợ vay ròng ÷ EBITDA",
            "detail": f"Năm {years[0]}–{y}: nợ vay ròng ÷ vốn chủ " + " → ".join(_ratio(v) for v in net)
                      + f"; D/E năm {y} {_ratio(debt[-1] / rows[-1]['equity'])} lần{_loans_note(y)}"}


DIVIDEND_YEARS = 3  # Chia cổ tức tiền vượt lợi nhuận 3 năm (owner, 23/12/2026)


def _dividends_over_sign(a: dict[int, dict[str, Decimal]], y: int) -> dict:
    """Bài Cấu trúc vốn, mục tỷ lệ trả cổ tức (owner, 23/12/2026): cash dividends paid over the last DIVIDEND_YEARS years above the parent's
    profit after tax of those years (profit less the non-controlling part). Summed over three years since a dividend is often paid the
    year after it was earned."""
    id_, label = "dividends_over_profit", "Chia cổ tức tiền vượt lợi nhuận 3 năm"
    years = list(range(y - DIVIDEND_YEARS + 1, y + 1))
    rows = [a.get(t, {}) for t in years]
    if not all(all(k in r for k in ("dividends_paid", "profit", "minority_profit")) for r in rows):
        return {"id": id_, "label": label, "flag": None, "detail": f"Cần cổ tức đã trả, LNST và phần cổ đông không kiểm soát {years[0]}–{y}"}
    paid = [-r["dividends_paid"] for r in rows]
    parent = [r["profit"] - r["minority_profit"] for r in rows]
    total_paid, total_parent = sum(paid, Decimal(0)), sum(parent, Decimal(0))
    share = f" (cổ tức bằng {_pct(total_paid / total_parent)} lợi nhuận)" if total_parent > 0 else ""
    return {"id": id_, "label": label, "flag": total_paid > 0 and total_paid > total_parent,
            "rule": f"tổng cổ tức tiền đã trả {DIVIDEND_YEARS} năm gần nhất (lưu chuyển tiền tệ) vượt tổng LNST công ty mẹ {DIVIDEND_YEARS} năm đó: "
                    "chia nhiều hơn số lãi làm ra, tiền chia lấy từ lợi nhuận cũ, vay hay bán tài sản; đọc cùng nợ vay ròng và dòng tiền tự do",
            "detail": f"Năm {years[0]}–{y}: cổ tức tiền đã trả {_bn(total_paid)}, LNST công ty mẹ {_bn(total_parent)}{share}; từng năm "
                      + ", ".join(f"{_bn(d)} / {_bn(p_)}" for d, p_ in zip(paid, parent))}


NET_DEBT_EBITDA = Decimal(3)  # Nợ vay ròng ÷ EBITDA cao (owner, 23/12/2026)


def _net_debt_ebitda_sign(a: dict[int, dict[str, Decimal]], y: int) -> dict:
    """Bài Chỉ số cấu trúc vốn HPG (owner, 23/12/2026): net borrowings (interest-bearing debt less cash and short-term investments) over
    the year's EBITDA (profit before tax + interest + depreciation), the years of EBITDA they take to repay, from NET_DEBT_EBITDA; borrowing
    net with EBITDA at or below nought cannot be repaid from it at all."""
    id_, label = "net_debt_ebitda_high", "Nợ vay ròng ÷ EBITDA cao"
    r = a.get(y, {})
    if not all(k in r for k in ("st_debt", "lt_debt", "cash", "st_investments", "pbt", "interest", "depreciation")):
        return {"id": id_, "label": label, "flag": None, "detail": f"Thiếu vay, tiền, đầu tư tài chính ngắn hạn, LNTT, lãi vay hoặc khấu hao năm {y}"}
    rule = (f"nợ vay ròng (nợ chịu lãi − tiền − đầu tư tài chính ngắn hạn) ÷ EBITDA năm gần nhất từ {_num(NET_DEBT_EBITDA, 0)} lần, hoặc còn vay "
            "ròng mà EBITDA không dương: cần trên 3 năm tạo tiền để trả hết nợ gốc; đọc thuyết minh vay, kỳ hạn nợ và kế hoạch đầu tư")
    debt = r["st_debt"] + r["lt_debt"] + r.get("convertible_bonds", Decimal(0)) + r.get("redeemable_preferred", Decimal(0))
    cash_like = r["cash"] + r["st_investments"]
    net, ebitda = debt - cash_like, r["pbt"] + r["interest"] + r["depreciation"]
    if net <= 0:
        return {"id": id_, "label": label, "flag": False, "rule": rule,
                "detail": f"Năm {y}: tiền và đầu tư tài chính ngắn hạn {_bn(cash_like)} nhiều hơn nợ vay {_bn(debt)}{_loans_note(y)}"}
    head = f"Năm {y}: nợ vay ròng {_bn(net)}, EBITDA {_bn(ebitda)} (LNTT + lãi vay + khấu hao): "
    if ebitda <= 0:
        return {"id": id_, "label": label, "flag": True, "rule": rule, "detail": head + "EBITDA không dương, không trả được nợ gốc từ EBITDA" + _loans_note(y)}
    years = net / ebitda
    return {"id": id_, "label": label, "flag": years >= NET_DEBT_EBITDA, "rule": rule, "detail": head + f"{_ratio(years)} năm EBITDA để trả hết nợ gốc{_loans_note(y)}"}


BORROWED_YEARS, BORROWED_PAYOUT = 3, Decimal("0.30")  # Vay để chia cổ tức (owner, 23/12/2026)


def _borrowed_dividend_sign(statements: dict) -> dict:
    """Bài Cấu trúc vốn, tỷ lệ trả cổ tức (owner, 23/12/2026): over the last BORROWED_YEARS years of the stored statements, cash dividends
    above free cash flow (CFO − capex), borrowings up by at least the shortfall since the year before them, and dividends from
    BORROWED_PAYOUT of the parent's profit: the dividend is paid with borrowed money. Summed over three years, as a dividend is often paid
    the year after it was earned and capital spending comes in waves."""
    id_, label = "borrowed_dividends", "Vay để chia cổ tức"
    years = sorted(statements.get("years") or {})
    last = years[-BORROWED_YEARS:]
    span = f"{last[0]}–{last[-1]}" if last else "3 năm gần nhất"
    base = str(int(last[0]) - 1) if last else None
    rows = [statements["years"].get(y, {}) for y in last]
    def num(r, k):
        v = r.get(k)
        return None if v is None else Decimal(str(v))
    def debt(r):
        st, lt = num(r, "st_debt"), num(r, "lt_debt")
        return None if st is None or lt is None else st + lt
    figures = [[num(r, k) for k in ("dividends_paid", "cfo", "capex", "npat_parent")] for r in rows]
    start = debt((statements.get("years") or {}).get(base, {})) if base else None
    end = debt(rows[-1]) if rows else None
    if len(last) < BORROWED_YEARS or any(None in f for f in figures) or start is None or end is None:
        return {"id": id_, "label": label, "flag": None,
                "detail": f"Cần cổ tức đã trả, CFO, capex, LNST công ty mẹ {span} và vay cuối {base}–{last[-1]}" if last else
                          "Cần cổ tức đã trả, CFO, capex, LNST công ty mẹ và vay 4 năm"}
    paid = sum((-f[0] for f in figures), Decimal(0))
    free = sum((f[1] + f[2] for f in figures), Decimal(0))
    profit = sum((f[3] for f in figures), Decimal(0))
    short, rise = paid - free, end - start
    share = paid / profit if profit > 0 else None
    flag = paid > 0 and short > 0 and rise >= short and share is not None and share >= BORROWED_PAYOUT
    return {"id": id_, "label": label, "flag": flag,
            "rule": f"{BORROWED_YEARS} năm gần nhất: cổ tức tiền đã trả vượt dòng tiền tự do (CFO − capex), nợ vay tăng ít nhất bằng phần thiếu, và "
                    f"cổ tức từ {_pct(BORROWED_PAYOUT, 0)} LNST công ty mẹ: tiền chia là tiền vay; đọc kế hoạch đầu tư và nợ vay ròng",
            "detail": f"Năm {span}: cổ tức tiền đã trả {_bn(paid)}, dòng tiền tự do (CFO − capex) {_bn(free)}, thiếu {_bn(short)}; nợ vay "
                      f"{'tăng' if rise >= 0 else 'giảm'} {_bn(abs(rise))} (cuối {base} → cuối {last[-1]})"
                      + (f"; cổ tức bằng {_pct(share)} LNST công ty mẹ 3 năm" if share is not None else "; LNST công ty mẹ 3 năm không dương")}


DEBT_FUNDED_YEARS, DEBT_FUNDED_GAP, DEBT_FUNDED_EQUITY = 3, Decimal("0.50"), Decimal("0.10")  # Đầu tư lớn chủ yếu bằng nợ vay (owner, 25/12/2026)


def _debt_funded_sign(statements: dict) -> dict:
    """Bài Chỉ số cấu trúc vốn HPG (owner, 25/12/2026): over three years capital spending above the cash operations brought in, and net
    borrowings up by DEBT_FUNDED_GAP of that gap or more and by DEBT_FUNDED_EQUITY of equity or more: the build-out rests on lenders until
    the new capacity earns. Not lit when the gap comes mostly from operations losing cash, which is not investment."""
    from investment_agent.valuation.statement_table import net_debt
    id_, label = "debt_funded_capex", "Đầu tư lớn chủ yếu bằng nợ vay"
    years = statements.get("years") or {}
    last = max(years, default=None)
    if last is None:
        return {"id": id_, "label": label, "flag": None, "detail": "Cần CFO, CAPEX, nợ vay, tiền và vốn chủ của 4 năm"}
    window, base = [str(int(last) - k) for k in range(DEBT_FUNDED_YEARS)][::-1], str(int(last) - DEBT_FUNDED_YEARS)
    span = f"{window[0]}–{last}"
    num = lambda y, k: None if (years.get(y) or {}).get(k) is None else Decimal(str(years[y][k]))  # noqa: E731
    flows = [(num(y, "cfo"), num(y, "capex")) for y in window]
    then, now, equity = net_debt(years.get(base) or {}), net_debt(years[last]), num(last, "equity")
    if any(None in f for f in flows) or None in (then, now, equity) or equity <= 0:
        return {"id": id_, "label": label, "flag": None,
                "detail": f"Cần CFO, CAPEX {span}, nợ vay và tiền cuối {base}, {last}, vốn chủ dương cuối {last}"}
    cfo, capex = sum((f[0] for f in flows), Decimal(0)), -sum((f[1] for f in flows), Decimal(0))
    gap, rise = capex - cfo, now - then
    head = f"Năm {span}: CAPEX {_bn(capex)}, dòng tiền kinh doanh {_bn(cfo)}"
    move = f"nợ vay ròng {'tăng' if rise >= 0 else 'giảm'} {_bn(abs(rise))} (cuối {base} {_bn(then)} → cuối {last} {_bn(now)})"
    rule = (f"{DEBT_FUNDED_YEARS} năm gần nhất: CAPEX vượt dòng tiền kinh doanh, nợ vay ròng tăng từ {_pct(DEBT_FUNDED_GAP, 0)} phần thiếu và từ "
            f"{_pct(DEBT_FUNDED_EQUITY, 0)} vốn chủ, cuối kỳ còn dương: dự án dựa vào chủ nợ tới khi công suất mới ra tiền; xem tiến độ dự án, kỳ hạn "
            "và lãi suất vay, khả năng trả lãi")
    if gap <= 0:
        return {"id": id_, "label": label, "flag": False, "rule": rule, "detail": f"{head}, đủ cho đầu tư; {move}"}
    burnt = capex < -cfo
    flag = not burnt and now > 0 and rise >= DEBT_FUNDED_GAP * gap and rise >= DEBT_FUNDED_EQUITY * equity
    tail = (f", bằng {_pct(rise / gap)} phần thiếu và {_pct(rise / equity)} vốn chủ" if rise > 0 else "") + (
        "; phần thiếu chủ yếu do kinh doanh âm tiền, không phải do đầu tư" if burnt else "")
    return {"id": id_, "label": label, "flag": flag, "rule": rule, "detail": f"{head}, thiếu {_bn(gap)}; {move}{tail}"}


PILING_DAYS, PILING_GAP = Decimal(30), Decimal("0.20")  # Tồn kho phình nhanh hơn doanh thu (owner, 22/12/2026)


def _inventory_days(a: dict[int, dict[str, Decimal]], y: int) -> Decimal | None:
    """Days in inventory of year y: inventory averaged over the year's end and the year before's, over cost of sales, 365 days."""
    cur, prev = a.get(y, {}), a.get(y - 1, {})
    if any(k not in r for r, k in ((cur, "cogs"), (cur, "inventory"), (prev, "inventory"))) or abs(cur["cogs"]) <= 0:
        return None
    return (cur["inventory"] + prev["inventory"]) / 2 / abs(cur["cogs"]) * 365


def _inventory_piling_sign(a: dict[int, dict[str, Decimal]], y: int) -> dict:
    """Bài Chỉ số hoạt động HPG (owner, 22/12/2026): days in inventory up PILING_DAYS or more on the year before while inventory grows
    PILING_GAP or more faster than revenue: goods that do not sell, or costs kept in the stock instead of the cost of sales."""
    label = "Tồn kho phình nhanh hơn doanh thu"
    now, then = _inventory_days(a, y), _inventory_days(a, y - 1)
    cur, prev = a.get(y, {}), a.get(y - 1, {})
    if now is None or then is None or not all(r.get(k, 0) > 0 for r in (cur, prev) for k in ("inventory", "revenue")):
        return {"id": "inventory_piling", "label": label, "flag": None,
                "detail": f"Cần giá vốn và hàng tồn kho {y - 2}–{y}, doanh thu {y - 1}–{y}"}
    inv, rev = cur["inventory"] / prev["inventory"] - 1, cur["revenue"] / prev["revenue"] - 1
    return {"id": "inventory_piling", "label": label, "flag": now - then >= PILING_DAYS and inv - rev >= PILING_GAP,
            "rule": f"số ngày tồn kho tăng từ {_num(PILING_DAYS, 0)} ngày so với năm trước và tồn kho tăng nhanh hơn doanh thu từ "
                    f"{_num(PILING_GAP * 100, 0)} điểm %: hàng khó bán, hoặc chi phí được giữ lại trong tồn kho thay vì vào giá vốn; đọc thuyết minh "
                    "hàng tồn kho (thành phẩm, hàng gửi bán, dự phòng giảm giá)",
            "detail": f"Năm {y}: số ngày tồn kho {_num(now, 0)} ngày (năm {y - 1}: {_num(then, 0)} ngày, "
                      f"{'tăng' if now >= then else 'giảm'} {_num(abs(now - then), 0)} ngày); tồn kho {'+' if inv >= 0 else ''}{_pct(inv)}, "
                      f"doanh thu {'+' if rev >= 0 else ''}{_pct(rev)}"}


def _deferred_sign(cur: dict, y: int) -> dict:
    """A deferred tax benefit (a negative deferred charge) lowers the tax expense without any cash: a tenth or more of the profit after tax."""
    label = "Lợi nhuận nhờ thuế hoãn lại"
    if "profit" not in cur or "tax_deferred" not in cur:
        return {"id": "deferred_tax_profit", "label": label, "flag": None,
                "detail": f"Thiếu LNST hoặc thuế TNDN hoãn lại năm {y} (có sau lần cập nhật báo cáo tới)"}
    if cur["profit"] <= 0:
        return {"id": "deferred_tax_profit", "label": label, "flag": None, "detail": f"Năm {y}: LNST {_bn(cur['profit'])}; tỷ trọng không có nghĩa khi lỗ"}
    share = -cur["tax_deferred"] / cur["profit"]
    return {"id": "deferred_tax_profit", "label": label, "flag": share >= DEFERRED_SHARE,
            "rule": f"thu nhập thuế hoãn lại (chi phí thuế hoãn lại âm) từ {_num(DEFERRED_SHARE * 100, 0)}% LNST: ghi giảm chi phí thuế mà không có tiền, "
                    "dựa trên ước tính lỗ được chuyển, chênh lệch tạm thời sẽ khấu trừ sau; đọc thuyết minh tài sản thuế thu nhập hoãn lại",
            "detail": f"Năm {y}: thu nhập thuế hoãn lại {_bn(max(-cur['tax_deferred'], Decimal(0)))} (chi phí thuế TNDN hoãn lại {_bn(cur['tax_deferred'])}) "
                      f"trên LNST {_bn(cur['profit'])}: {_pct(share)}"}


def _tax_rate(row: dict) -> Decimal | None:
    return row["tax"] / row["pbt"] if "tax" in row and row.get("pbt", Decimal(0)) > 0 else None


def _tax_rate_sign(cur: dict, prev: dict, y: int) -> dict:
    """A profitable year whose tax expense is under a tenth of profit before tax: incentives by project or place, losses carried forward,
    profit that bears no tax (a bargain purchase gain); the notes on income tax tell which."""
    label = "Thuế suất thực tế thấp"
    if "tax" not in cur or "pbt" not in cur:
        return {"id": "low_tax_rate", "label": label, "flag": None, "detail": f"Thiếu chi phí thuế TNDN hoặc LNTT năm {y} (có sau lần cập nhật báo cáo tới)"}
    if cur["pbt"] <= 0:
        return {"id": "low_tax_rate", "label": label, "flag": None, "detail": f"Năm {y}: lỗ trước thuế {_bn(cur['pbt'])}; thuế suất không có nghĩa khi lỗ"}
    rate, before = _tax_rate(cur), _tax_rate(prev)
    parts = f" (hiện hành {_bn(cur['tax_current'])}, hoãn lại {_bn(cur['tax_deferred'])})" if "tax_current" in cur and "tax_deferred" in cur else ""
    then = f"; năm {y - 1}: {_pct(before)}" if before is not None else ""
    return {"id": "low_tax_rate", "label": label, "flag": rate < LOW_TAX_RATE,
            "rule": f"có lãi trước thuế nhưng chi phí thuế TNDN dưới {_num(LOW_TAX_RATE * 100, 0)}% LNTT (thuế suất phổ thông 20%): ưu đãi theo dự án, địa bàn, "
                    "chuyển lỗ, hay phần lợi nhuận không chịu thuế; đọc thuyết minh thuế TNDN",
            "detail": f"Năm {y}: chi phí thuế TNDN {_bn(cur['tax'])}{parts} trên LNTT {_bn(cur['pbt'])}: {_pct(rate)}{then}"}


def _gross_margin(row: dict) -> Decimal | None:
    return row["gross_profit"] / row["revenue"] if "gross_profit" in row and row.get("revenue", Decimal(0)) > 0 else None


def _margin_swing_sign(a: dict[int, dict[str, Decimal]], y: int) -> dict:
    """The latest gross margin from ten points above or below the average of the four years before: raw material prices, a change of
    business mix, a restatement of the cost of sales; the notes on cost of sales tell which."""
    label = "Biên gộp lệch mạnh"
    years = list(range(y - 4, y))
    margins = {yr: _gross_margin(a.get(yr, {})) for yr in [*years, y]}
    if any(v is None for v in margins.values()):
        return {"id": "gross_margin_swing", "label": label, "flag": None,
                "detail": f"Cần doanh thu thuần và lãi gộp {y - 4}–{y} (có sau lần cập nhật báo cáo tới)"}
    average = sum(margins[yr] for yr in years) / 4
    gap = margins[y] - average
    return {"id": "gross_margin_swing", "label": label, "flag": abs(gap) >= MARGIN_SWING,
            "rule": f"biên gộp năm gần nhất cao hơn hoặc thấp hơn trung bình 4 năm liền trước từ {_num(MARGIN_SWING * 100, 0)} điểm %: giá nguyên liệu, "
                    "cơ cấu mảng kinh doanh đổi, hay điều chỉnh hồi tố giá vốn; đọc thuyết minh giá vốn",
            "detail": f"Năm {y}: biên gộp {_pct(margins[y])} (lãi gộp {_bn(a[y]['gross_profit'])} / doanh thu {_bn(a[y]['revenue'])}); trung bình {y - 4}–{y - 1}: "
                      f"{_pct(average)} ({' · '.join(_pct(margins[yr]) for yr in years)}); lệch {'+' if gap >= 0 else ''}{_num(gap * 100, 1)} điểm"}


def _revenue_jump_sign(cur: dict, prev: dict, y: int) -> dict:
    """Revenue at least doubled while selling and admin costs stayed where they were: the sales may be invoices between related companies
    with no selling behind them (SRA 2018, 391 tỷ of revenue with 147 triệu of selling costs)."""
    label = "Doanh thu tăng vọt, chi phí bán hàng không theo"
    if any(k not in r for r in (cur, prev) for k in ("revenue", "selling", "admin")):
        return {"id": "revenue_jump_costs", "label": label, "flag": None,
                "detail": f"Thiếu doanh thu hoặc chi phí bán hàng, quản lý năm {y - 1}–{y} (có sau lần cập nhật báo cáo tới)"}
    costs = {yr: abs(r["selling"]) + abs(r["admin"]) for yr, r in ((y, cur), (y - 1, prev))}
    if cur["revenue"] <= 0 or prev["revenue"] <= 0:
        return {"id": "revenue_jump_costs", "label": label, "flag": None, "detail": f"Năm {y - 1}–{y}: doanh thu không dương, không so được"}
    if costs[y - 1] == 0:
        return {"id": "revenue_jump_costs", "label": label, "flag": None,
                "detail": f"Năm {y - 1}: chi phí bán hàng và quản lý bằng 0, không so được tỷ lệ"}
    growth = cur["revenue"] / prev["revenue"] - 1
    now, before = costs[y] / cur["revenue"], costs[y - 1] / prev["revenue"]
    return {"id": "revenue_jump_costs", "label": label, "flag": growth >= REVENUE_JUMP and now <= COSTS_KEPT * before,
            "rule": f"doanh thu năm gần nhất tăng từ {_num(REVENUE_JUMP * 100, 0)}% mà tỷ lệ chi phí bán hàng và quản lý trên doanh thu còn một nửa năm "
                    "trước trở xuống: bán nhiều hơn hẳn mà không tốn thêm chi phí bán hàng, có thể là hóa đơn giữa các công ty liên quan; đọc "
                    "thuyết minh doanh thu, phải thu khách hàng và giao dịch với bên liên quan",
            "detail": f"Năm {y}: doanh thu {_bn(cur['revenue'])}, {'+' if growth >= 0 else ''}{_pct(growth)} so với năm {y - 1} ({_bn(prev['revenue'])}); "
                      f"chi phí bán hàng và quản lý {_bn(costs[y])}, bằng {_pct(now)} doanh thu (năm {y - 1}: {_bn(costs[y - 1])}, {_pct(before)})"}


def _issue_outflow_sign(cur: dict, prev: dict, y: int, sector: str | None) -> dict:
    """Cash raised by issuing shares that went straight out again as prepayments, long-term investments, other receivables or loans: SRA raised
    160 tỷ in 2019 and 180 tỷ in 2021, and the money ran into long-term investments and prepayments to related companies. Only the lines
    VNDirect gives for both years are added; none, not evaluated."""
    label = "Tiền tăng vốn chạy vào trả trước, đầu tư, cho vay"
    if prev.get("total_assets", Decimal(0)) <= 0 or "issue_cash" not in cur:
        return {"id": "issue_cash_outflow", "label": label, "flag": None,
                "detail": f"Thiếu tổng tài sản năm {y - 1} hoặc tiền thu phát hành năm {y} (có sau lần cập nhật báo cáo tới)"}
    issue, opening = cur["issue_cash"], prev["total_assets"]
    if issue <= 0:
        return {"id": "issue_cash_outflow", "label": label, "flag": False, "detail": f"Năm {y}: không có tiền thu từ phát hành cổ phiếu"}
    head = f"Năm {y}: tiền thu phát hành {_bn(issue)} ({_pct(issue / opening)} tổng tài sản đầu năm)"
    if issue < ISSUE_FLOOR * opening:
        return {"id": "issue_cash_outflow", "label": label, "flag": False, "detail": f"{head}, dưới {_num(ISSUE_FLOOR * 100, 0)}% tổng tài sản đầu năm"}
    moves = _long_moves(cur, prev, ISSUE_PARTS)
    if not moves:
        return {"id": "issue_cash_outflow", "label": label, "flag": None,
                "detail": f"{head}; thiếu các dòng trả trước, đầu tư dài hạn, phải thu khác, cho vay năm {y - 1}–{y}"}
    grown = sum(moves.values(), Decimal(0))
    parts = ", ".join(f"{ISSUE_PARTS[k]} {'+' if v >= 0 else '−'}{_bn(abs(v))}" for k, v in sorted(moves.items(), key=lambda kv: -abs(kv[1])) if v != 0)
    absent = [ISSUE_PARTS[k] for k in ISSUE_PARTS if k not in moves]
    detail = (f"{head}; trả trước người bán, đầu tư dài hạn, phải thu khác, cho vay tăng {_bn(grown) if grown >= 0 else '−' + _bn(-grown)}, bằng "
              f"{_pct(grown / issue)} số tiền đó" + (f" ({parts})" if parts else "") + (f"; không có dòng {', '.join(absent)}" if absent else ""))
    if sector == "Bất động sản":
        detail += ". Bất động sản: trả trước mua đất, góp vốn dự án là việc thường; đọc thuyết minh xem trả trước cho ai, cho dự án nào"
    flag = grown >= ISSUE_OUTFLOW * issue
    if not flag and y >= UNSPLIT_SINCE and prev.get("st_loans_receivable", Decimal(0)) > 0 and "st_loans_receivable" not in cur:
        flag, detail = None, detail + f". Cho vay ngắn hạn năm {y - 1} {_bn(prev['st_loans_receivable'])}, {LOANS_UNSPLIT}: chưa đánh giá được"
    return {"id": "issue_cash_outflow", "label": label, "flag": flag,
            "rule": f"tiền thu từ phát hành cổ phiếu trong năm từ {_num(ISSUE_FLOOR * 100, 0)}% tổng tài sản đầu năm, và trả trước người bán, đầu tư "
                    f"dài hạn, phải thu khác, cho vay cùng năm tăng từ {_num(ISSUE_OUTFLOW * 100, 0)}% số tiền đó: tiền huy động chạy ra ngay sang "
                    "bên khác thay vì vào hoạt động kinh doanh; đọc thuyết minh xem trả trước, cho vay, đầu tư vào ai (bên liên quan?)",
            "detail": detail}


def _signed_bn(x: Decimal) -> str:
    return f"{'+' if x >= 0 else '−'}{_bn(abs(x))}"


def _shift_sign(cur: dict, prev: dict, y: int) -> dict:
    """Accruals shifting: receivables and prepayments that never turn into cash are cleaned out by moving them into long-term investments,
    construction in progress or long-term receivables and loans, out of the auditor's and the provisions' way (SRA 2019: long-term
    investments 0 → 229 tỷ as its receivables and prepayments fell). Only the long-term lines VNDirect gives for both years are added."""
    label = "Dồn tích dịch chuyển sang tài sản dài hạn"
    if any(k not in r for r in (cur, prev) for k in SHIFT_FROM) or cur.get("total_assets", Decimal(0)) <= 0:
        return {"id": "accrual_shift", "label": label, "flag": None,
                "detail": f"Thiếu phải thu khách hàng, trả trước người bán năm {y - 1}–{y} hoặc tổng tài sản năm {y} (có sau lần cập nhật báo cáo tới)"}
    down = sum((prev[k] - cur[k] for k in SHIFT_FROM), Decimal(0))
    if down <= 0:
        return {"id": "accrual_shift", "label": label, "flag": False,
                "detail": f"Năm {y}: phải thu khách hàng và trả trước người bán không giảm (tăng {_bn(-down)})"}
    moves = _long_moves(cur, prev, SHIFT_TO)
    up = sum(moves.values(), Decimal(0))
    parts = ", ".join(f"{SHIFT_TO[k]} {_signed_bn(v)}" for k, v in sorted(moves.items(), key=lambda kv: -abs(kv[1])) if v != 0)
    absent = [SHIFT_TO[k] for k in SHIFT_TO if k not in moves]
    return {"id": "accrual_shift", "label": label, "flag": down >= SHIFT_SHARE * cur["total_assets"] and up >= down,
            "rule": f"phải thu khách hàng và trả trước người bán giảm từ {_num(SHIFT_SHARE * 100, 0)}% tổng tài sản trong năm gần nhất, mà đầu tư dài "
                    "hạn, XDCB dở dang, phải thu khác dài hạn, cho vay dài hạn tăng ít nhất bằng mức giảm đó: khoản phải thu, trả trước không thu "
                    "được tiền có thể đã chuyển sang tài sản dài hạn để tránh trích lập dự phòng; đọc thuyết minh đầu tư, XDCB, phải thu dài hạn",
            "detail": f"Năm {y}: phải thu khách hàng và trả trước người bán giảm {_bn(down)} ({_pct(down / cur['total_assets'])} tổng tài sản); đầu tư dài "
                      f"hạn, XDCB dở dang, phải thu khác dài hạn, cho vay dài hạn {'tăng ' + _bn(up) if up >= 0 else 'giảm ' + _bn(-up)}"
                      + (f" ({parts})" if parts else "") + (f"; không có dòng {', '.join(absent)}" if absent else "")}


_FLOWS = ("profit", "issue_cash", "buyback_cash", "dividends_paid")


def _equity_outside_sign(cur: dict, prev: dict, y: int) -> dict:
    """Equity's change in the year that profit, shares issued or bought back and dividends paid do not explain, up or down, from a tenth of
    opening equity: a subsidiary sold, a restatement, exchange differences; the notes on changes in equity tell which."""
    label = "Vốn chủ thay đổi ngoài lợi nhuận"
    if "equity" not in cur or prev.get("equity", Decimal(0)) <= 0 or any(k not in cur for k in _FLOWS):
        return {"id": "equity_outside_profit", "label": label, "flag": None,
                "detail": f"Thiếu vốn chủ năm {y - 1}–{y}, LNST hoặc dòng tiền với cổ đông năm {y} (có sau lần cập nhật báo cáo tới)"}
    opening, closing = prev["equity"], cur["equity"]
    rest = closing - opening - sum((cur[k] for k in _FLOWS), Decimal(0))
    share = abs(rest) / opening
    return {"id": "equity_outside_profit", "label": label, "flag": share >= EQUITY_OUTSIDE,
            "rule": f"phần thay đổi vốn chủ không qua LNST, phát hành, mua lại cổ phiếu hay cổ tức (tăng hoặc giảm) từ {_num(EQUITY_OUTSIDE * 100, 0)}% vốn chủ "
                    "đầu năm: thoái vốn công ty con, điều chỉnh hồi tố, chênh lệch tỷ giá…; đọc thuyết minh thay đổi vốn chủ",
            "detail": f"Năm {y}: vốn chủ {_bn(closing)}, đầu năm {_bn(opening)}; LNST {_bn(cur['profit'])}, phát hành {_bn(cur['issue_cash'])}, "
                      f"mua lại {_bn(cur['buyback_cash'])}, cổ tức đã trả {_bn(cur['dividends_paid'])}; phần còn lại {_bn(rest)}, bằng {_pct(share)} vốn chủ đầu năm"}


def _accumulated_loss_sign(cur: dict, y: int) -> dict:
    """Retained earnings below zero, or parent equity below charter capital: no cash dividend while losses remain; part of the capital lost."""
    label = "Lỗ lũy kế, vốn chủ dưới vốn góp"
    parent = _parent(cur)
    if "retained" not in cur or cur.get("charter_capital", Decimal(0)) <= 0 or parent is None:
        return {"id": "accumulated_loss", "label": label, "flag": None,
                "detail": f"Thiếu LNST chưa phân phối, vốn góp hoặc vốn chủ năm {y} (có sau lần cập nhật báo cáo tới)"}
    capital = cur["charter_capital"]
    detail = f"Năm {y}: LNST chưa phân phối {_bn(cur['retained'])}; vốn chủ công ty mẹ {_bn(parent)}, bằng {_num(parent / capital, 2)} lần vốn góp {_bn(capital)}"
    # Nghị định 245/2025/NĐ-CP khoản 47 (signed text read 13/12/2026): point e of Article 120(1) also delists on accumulated losses
    # above the paid-in charter capital or negative equity on the latest audited annual statements
    grounds = ([f"Lỗ lũy kế {_bn(-cur['retained'])} vượt vốn góp {_bn(capital)}"] if -cur["retained"] > capital else []) + \
              ([f"Vốn chủ sở hữu âm ({_bn(cur['equity'])})"] if cur["equity"] < 0 else [])
    if grounds:
        detail += (f". {'; '.join(grounds)}: trường hợp hủy niêm yết bắt buộc nếu đúng trên BCTC năm đã kiểm toán (điểm e khoản 1 Điều 120 "
                   "Nghị định 155/2020/NĐ-CP, sửa đổi bởi Nghị định 245/2025/NĐ-CP)")
    return {"id": "accumulated_loss", "label": label, "flag": cur["retained"] < 0 or parent < capital,
            "rule": "LNST chưa phân phối âm (còn lỗ lũy kế thì chưa chia cổ tức tiền được), hoặc vốn chủ công ty mẹ dưới vốn góp (đã mất một phần vốn)",
            "detail": detail}


def _cover(row: dict) -> Decimal | None:
    return (row["pbt"] + row["interest"]) / row["interest"] if "pbt" in row and row.get("interest", Decimal(0)) > 0 else None


def _cover_sign(cur: dict, prev: dict, y: int) -> dict:
    """EBIT (profit before tax + interest) below INTEREST_COVER times interest expense, or not positive: a fall in profit soon leaves the interest unpaid."""
    label = "Khả năng trả lãi thấp"
    if "pbt" not in cur or "interest" not in cur:
        return {"id": "low_interest_cover", "label": label, "flag": None,
                "detail": f"Thiếu lợi nhuận trước thuế hoặc chi phí lãi vay năm {y} (có sau lần cập nhật báo cáo tới)"}
    if cur["interest"] <= 0:
        return {"id": "low_interest_cover", "label": label, "flag": None, "detail": f"Năm {y}: không có chi phí lãi vay"}
    ebit, cover, before = cur["pbt"] + cur["interest"], _cover(cur), _cover(prev)
    then = f"; năm {y - 1}: {_num(before, 1)} lần" if before is not None else ""
    return {"id": "low_interest_cover", "label": label, "flag": ebit <= 0 or cover < INTEREST_COVER,
            "rule": f"EBIT (lợi nhuận trước thuế + lãi vay) dưới {_num(INTEREST_COVER, 0)} lần chi phí lãi vay, hoặc không dương: lợi nhuận giảm một ít "
                    "là khó trả lãi; đọc thuyết minh vay (kỳ hạn, lãi suất, nợ đến hạn)",
            "detail": f"Năm {y}: EBIT {_bn(ebit)} (LNTT {_bn(cur['pbt'])} + lãi vay {_bn(cur['interest'])}) bằng {_num(cover, 1)} lần lãi vay{then}"}


COVER_WEAK_WINDOW, COVER_WEAK_YEARS = 5, 3  # owner, 25/12/2026: below INTEREST_COVER in at least 3 of the 5 latest years


def _cover_weak_sign(a: dict[int, dict[str, Decimal]], y: int) -> dict:
    """Khả năng trả lãi yếu kéo dài (owner, 25/12/2026; the AFA lesson on capital structure): EBIT below INTEREST_COVER times interest
    expense in most of five years is a way of financing, not one bad year. A year without interest is not weak; a year without the
    figures leaves the sign unassessed only when it could decide."""
    id_, label, window = "interest_cover_weak", "Khả năng trả lãi yếu kéo dài", range(y - COVER_WEAK_WINDOW + 1, y + 1)
    mark, weak, missing, paying, parts = _num(INTEREST_COVER, 0), 0, [], 0, []
    for t in window:
        row = a.get(t, {})
        if "interest" not in row or (row["interest"] > 0 and "pbt" not in row):
            missing.append(t)
            parts.append(f"{t} thiếu số")
        elif row["interest"] <= 0:
            parts.append(f"{t} không có lãi vay")
        else:
            cover = _cover(row)
            paying += 1
            weak += cover < INTEREST_COVER
            parts.append(f"{t} {_num(cover, 1)} lần")
    span = f"{window[0]}–{window[-1]}"
    if weak < COVER_WEAK_YEARS <= weak + len(missing):
        return {"id": id_, "label": label, "flag": None,
                "detail": f"Thiếu lợi nhuận trước thuế hoặc chi phí lãi vay năm {', '.join(map(str, missing))}; các năm có số: {weak} năm dưới {mark} lần"}
    if not paying:
        return {"id": id_, "label": label, "flag": None, "detail": f"{span}: không năm nào có chi phí lãi vay"}
    # where it is heading: the latest year against the first year with interest and the year before it
    covers = {t: c for t in window if (c := _cover(a.get(t, {}))) is not None}
    others = [covers[min(covers)], covers[y - 1]] if y in covers and y - 1 in covers and len(covers) >= 3 else []
    way = "" if not others else ("đang hồi phục" if covers[y] > max(others) else "đang xấu đi" if covers[y] < min(others) else "chưa rõ chiều")
    return {"id": id_, "label": label, "flag": weak >= COVER_WEAK_YEARS,
            "rule": f"EBIT (lợi nhuận trước thuế + lãi vay) dưới {mark} lần chi phí lãi vay trong ít nhất {COVER_WEAK_YEARS} trên {COVER_WEAK_WINDOW} "
                    "năm gần nhất: trả lãi khó là chuyện của cơ cấu vốn, không phải của một năm kém; xem nợ vay có giảm không và EBIT có đủ ổn định "
                    "để gánh nợ đó",
            "detail": f"{span}: {weak} năm dưới {mark} lần ({'; '.join(parts)})" + (f"; năm {y} {way}" if way else "")}


def _parent(row: dict) -> Decimal | None:
    return row["equity"] - row.get("minority_equity", Decimal(0)) if "equity" in row else None


def _goodwill_sign(cur: dict, prev: dict, y: int) -> dict:
    """Goodwill from a tenth of parent equity: paid above the net assets bought; written off if the deal disappoints, it cuts equity."""
    label = "Lợi thế thương mại lớn"
    parent = _parent(cur)
    if "goodwill" not in cur and y >= UNSPLIT_SINCE and parent is not None and parent > 0:
        return _goodwill_unsplit(cur, prev, y, label, parent)
    if "goodwill" not in cur or parent is None or parent <= 0:
        return {"id": "goodwill_large", "label": label, "flag": None,
                "detail": f"Thiếu lợi thế thương mại hoặc vốn chủ năm {y}, hoặc vốn chủ công ty mẹ không dương (có sau lần cập nhật báo cáo tới)"}
    goodwill, before, before_parent = cur["goodwill"], prev.get("goodwill"), _parent(prev)
    share = goodwill / parent
    then = (f"; năm {y - 1}: {_bn(before)}" + (f" ({_pct(before / before_parent)})" if before_parent and before_parent > 0 else "")) if before is not None else ""
    return {"id": "goodwill_large", "label": label, "flag": goodwill > 0 and share >= GOODWILL_SHARE,
            "rule": f"lợi thế thương mại từ {_num(GOODWILL_SHARE * 100, 0)}% vốn chủ công ty mẹ: phần trả cao hơn tài sản thuần khi mua công ty; nếu thương "
                    "vụ không như kỳ vọng, khoản này có thể bị xóa sổ và làm giảm vốn chủ; đọc thuyết minh hợp nhất kinh doanh",
            "detail": f"Năm {y}: lợi thế thương mại {_bn(goodwill)}, bằng {_pct(share)} vốn chủ công ty mẹ {_bn(parent)}{then}"}


def _goodwill_page(out: dict, record: dict | None) -> dict:
    """The document and page of a goodwill read from the company's own statement, from 2026 (market/goodwill_notes; owner, 29/12/2026)."""
    year = max(((record or {}).get("annual") or {}), default=None)
    page = ((record or {}).get("goodwill_bctc") or {}).get(year)
    if not page:
        return out
    said = f"; số năm {year} đọc từ {page['tai_lieu']}, trang {page['trang']} (khớp số VNDirect)"
    return {**out, "signs": [{**s, "detail": s["detail"] + said} if s["id"] == "goodwill_large" else s for s in out["signs"]]}


def _goodwill_unsplit(cur: dict, prev: dict, y: int, label: str, parent: Decimal) -> dict:
    """From 2026 goodwill sits in the other long-term assets: that whole line below the threshold settles that goodwill is not large; from
    the threshold up its goodwill part is not known."""
    head = f"Năm {y}: từ 2026 nguồn không tách riêng lợi thế thương mại (Thông tư 99, nằm trong Tài sản dài hạn khác)"
    before, holder = prev.get("goodwill"), cur.get("other_long_item")
    then = f"; năm {y - 1}: {_bn(before)}" if before is not None else ""
    if holder is None:
        return {"id": "goodwill_large", "label": label, "flag": None, "detail": f"{head}: chưa đánh giá được{then}"}
    whole = f"cả dòng đó {_bn(holder)}, bằng {_pct(holder / parent)} vốn chủ công ty mẹ {_bn(parent)}"
    if holder < GOODWILL_SHARE * parent:
        return {"id": "goodwill_large", "label": label, "flag": False, "detail": f"{head}; {whole}, nên lợi thế thương mại chưa thể lớn{then}"}
    return {"id": "goodwill_large", "label": label, "flag": None,
            "detail": f"{head}; {whole}, không biết bao nhiêu là lợi thế thương mại: chưa đánh giá được, đọc thuyết minh{then}"}


def _loans_note(y: int) -> str:
    """Beside the labels that take short-term investments as money at hand."""
    return "; đầu tư ngắn hạn từ 2026 có thể gồm cả khoản cho vay (Thông tư 99), không chắc rút được như tiền gửi" if y >= UNSPLIT_SINCE else ""


def _long_moves(cur: dict, prev: dict, lines: dict) -> dict[str, Decimal]:
    """The change of each line both years give. Long-term loans the source stops splitting out sit in the long-term investments of the later
    year, so they are added to the earlier year's: the move from line to line is no money going out."""
    moves = {k: cur[k] - prev[k] for k in lines if k in cur and k in prev}
    if "lt_investments" in moves and "lt_loans_receivable" in prev and "lt_loans_receivable" not in cur:
        moves["lt_investments"] -= prev["lt_loans_receivable"]
    return moves


def _prepaid_sign(cur: dict, prev: dict, y: int) -> dict:
    """Prepaid expenses (short + long term) growing faster than revenue by a material amount: costs paid and kept as an asset, to be
    expensed in later years; the notes say what went in and over how many years."""
    label, keys = "Chi phí trả trước tăng nhanh hơn doanh thu", ("prepaid_st", "prepaid_lt", "revenue")
    if not (all(k in cur for k in keys + ("pbt",)) and all(k in prev for k in keys)) or prev["prepaid_st"] + prev["prepaid_lt"] <= 0 or prev["revenue"] <= 0:
        return {"id": "prepaid_outpace_revenue", "label": label, "flag": None,
                "detail": f"Thiếu chi phí trả trước, doanh thu hoặc lợi nhuận trước thuế năm {y - 1}–{y}, hoặc năm {y - 1} không có chi phí trả trước "
                          "(có sau lần cập nhật báo cáo tới)"}
    now, before, pbt = cur["prepaid_st"] + cur["prepaid_lt"], prev["prepaid_st"] + prev["prepaid_lt"], cur["pbt"]
    growth, revenue = now / before - 1, cur["revenue"] / prev["revenue"] - 1
    rise = now - before
    material = pbt <= 0 or rise >= PREPAID_MATERIAL * pbt
    sign_ = lambda x: "+" if x >= 0 else ""  # noqa: E731
    weight = f"bằng {_pct(rise / pbt)} lợi nhuận trước thuế {_bn(pbt)}" if pbt > 0 else f"doanh nghiệp lỗ trước thuế {_bn(pbt)}"
    return {"id": "prepaid_outpace_revenue", "label": label, "flag": growth - revenue >= PREPAID_GAP and rise > 0 and material,
            "rule": f"tổng chi phí trả trước (ngắn và dài hạn) tăng nhanh hơn doanh thu từ {_num(PREPAID_GAP * 100, 0)} điểm % trở lên và phần tăng thêm từ "
                    f"{_num(PREPAID_MATERIAL * 100, 0)}% lợi nhuận trước thuế (lỗ thì chỉ cần tăng nhanh hơn): chi phí đã trả được giữ ở tài sản, sẽ phân bổ "
                    "vào các năm sau; đọc thuyết minh xem khoản gì và phân bổ bao nhiêu năm",
            "detail": f"Năm {y}: chi phí trả trước {_bn(now)} (ngắn hạn {_bn(cur['prepaid_st'])}, dài hạn {_bn(cur['prepaid_lt'])}), {sign_(growth)}{_pct(growth)} "
                      f"so với {_bn(before)} năm {y - 1}; doanh thu {sign_(revenue)}{_pct(revenue)}; phần tăng thêm {_bn(rise)} {weight}"}


def _long_assets_sign(a: dict[int, dict[str, Decimal]], y: int) -> dict:
    """Long-term assets (total less current) grown by half or more in three years while net revenue lags 30 points: new capacity that has
    not sold yet, whose depreciation and interest come first (Bảng cân đối kế toán, Long Phan)."""
    id_, label = "long_assets_outpace_revenue", "Tài sản dài hạn tăng mà doanh thu chưa theo"
    start = y - LONG_YEARS
    rows = [a.get(start, {}), a.get(y, {})]
    if not all(all(k in r for k in ("total_assets", "current_assets", "revenue")) for r in rows):
        return {"id": id_, "label": label, "flag": None,
                "detail": f"Thiếu tổng tài sản, tài sản ngắn hạn hoặc doanh thu thuần năm {start} hoặc {y} (có sau lần cập nhật báo cáo tới)"}
    then, now = (r["total_assets"] - r["current_assets"] for r in rows)
    rev_then, rev_now = rows[0]["revenue"], rows[1]["revenue"]
    if then <= 0 or rev_then <= 0:
        return {"id": id_, "label": label, "flag": None, "detail": f"Tài sản dài hạn hoặc doanh thu thuần năm {start} không dương, không so được"}
    growth, revenue = now / then - 1, rev_now / rev_then - 1
    sign_ = lambda x: "+" if x >= 0 else ""  # noqa: E731
    return {"id": id_, "label": label, "flag": now >= LONG_GROWTH * then and revenue <= growth - LONG_GAP,
            "rule": f"tài sản dài hạn (tổng tài sản − tài sản ngắn hạn) gấp từ {_num(LONG_GROWTH, 1)} lần sau {LONG_YEARS} năm mà doanh thu thuần tăng "
                    f"chậm hơn từ {_num(LONG_GAP * 100, 0)} điểm % trở lên: công suất mới (CAPEX) chưa ra doanh thu, khấu hao và lãi vay đến trước; "
                    "xem XDCB dở dang, đầu tư dài hạn, lợi thế thương mại trong Bảng cân đối rút gọn",
            "detail": f"Tài sản dài hạn (tổng tài sản − tài sản ngắn hạn) năm {start}: {_bn(then)}, năm {y}: {_bn(now)} ({sign_(growth)}{_pct(growth)}); "
                      f"doanh thu thuần năm {start}: {_bn(rev_then)}, năm {y}: {_bn(rev_now)} ({sign_(revenue)}{_pct(revenue)})"}


def _cip_signs(a: dict[int, dict[str, Decimal]], y: int) -> list[dict]:
    """Construction in progress growing for years (a project late, or costs kept as an asset), and moved into fixed assets (depreciation
    will rise). VNDirect has only year-end balances, not the additions and transfers of the notes."""
    out = []
    span = list(range(y - CIP_YEARS, y + 1))
    label = "XDCB dở dang phình kéo dài"
    if all("cip" in a.get(yr, {}) for yr in span) and a[y].get("ppe_net", Decimal(0)) > 0:
        cip, net = [a[yr]["cip"] for yr in span], a[y]["ppe_net"]
        share = cip[-1] / net
        out.append({"id": "cip_growth", "label": label, "flag": all(b > c for c, b in zip(cip, cip[1:])) and share >= CIP_SHARE,
                    "rule": f"XDCB dở dang tăng {CIP_YEARS} năm liên tiếp và năm gần nhất từ {_num(CIP_SHARE * 100, 0)}% TSCĐ hữu hình còn lại; "
                            "dự án có thể chậm, hoặc chi phí đang giữ ở tài sản thay vì ghi vào chi phí: đọc thuyết minh XDCB",
                    "detail": "XDCB dở dang " + " · ".join(f"{yr}: {_bn(v)}" for yr, v in zip(span, cip))
                              + f"; năm {y} bằng {_pct(share)} TSCĐ hữu hình còn lại {_bn(net)}"})
    else:
        out.append({"id": "cip_growth", "label": label, "flag": None,
                    "detail": f"Thiếu XDCB dở dang {y - CIP_YEARS}–{y} hoặc TSCĐ hữu hình năm {y} (có sau lần cập nhật báo cáo tới)"})
    label = "XDCB dở dang vừa kết chuyển"
    cur, prev = a.get(y, {}), a.get(y - 1, {})
    if all(k in cur for k in ("cip", "ppe_gross")) and all(k in prev for k in ("cip", "ppe_gross")) and prev.get("ppe_net", Decimal(0)) > 0:
        before, now, base = prev["cip"], cur["cip"], prev["ppe_net"]
        # the year's additions from the notes when there (Thuyết minh tự động): the year-end change is netted down by disposals
        from_notes = "ppe_cost_add" in cur
        fall, rise = before - now, cur["ppe_cost_add"] if from_notes else cur["ppe_gross"] - prev["ppe_gross"]
        material = before >= CIP_MATERIAL * base
        dep = (f"; khấu hao {y - 1}: {_bn(prev['depreciation'])}, {y}: {_bn(cur['depreciation'])}"
               if "depreciation" in cur and "depreciation" in prev else "")
        change = f"giảm {_pct(fall / before)}" if before > 0 and fall >= 0 else "không giảm"
        out.append({"id": "cip_transfer", "label": label,
                    "flag": material and before > 0 and fall >= CIP_DROP * before and rise >= CIP_COST_SHARE * fall,
                    "rule": f"XDCB dở dang giảm từ {_num(CIP_DROP * 100, 0)}% so với năm trước, khi năm trước đã từ {_num(CIP_MATERIAL * 100, 0)}% TSCĐ "
                            f"hữu hình còn lại, và nguyên giá TSCĐ hữu hình tăng ít nhất {_num(CIP_COST_SHARE * 100, 0)}% phần giảm đó: dự án đã đưa vào "
                            "dùng, khấu hao các kỳ sau sẽ tăng",
                    "detail": f"Năm {y}: XDCB dở dang {_bn(now)}, năm {y - 1}: {_bn(before)} ({change}, bằng {_pct(before / base)} TSCĐ hữu hình "
                              f"còn lại năm {y - 1}); " + (f"nguyên giá TSCĐ hữu hình tăng trong năm {_bn(rise)} (thuyết minh)" if from_notes
                              else f"nguyên giá TSCĐ hữu hình {'tăng' if rise >= 0 else 'giảm'} {_bn(abs(rise))}") + dep})
    else:
        out.append({"id": "cip_transfer", "label": label, "flag": None,
                    "detail": f"Thiếu XDCB dở dang, nguyên giá hoặc TSCĐ hữu hình năm {y - 1}–{y} (có sau lần cập nhật báo cáo tới)"})
    return out


# Financial sectors: Piotroski's criteria do not fit their statements, so a health score of the app's own choosing from the
# sector ratios VNDirect publishes, latest quarter against the same quarter a year before; levels scale Piotroski's cut-offs.
_PCT2, _PCT1, _PCT0 = (lambda x, p=2: _pct(x, p)), (lambda x, p=1: _pct(x, p)), (lambda x, p=0: _pct(x, p))
_TIMES = lambda x, p=2: f"{_ratio(x, p)} lần"  # noqa: E731
_ROAA = [("roaa", "ROAA dương", "ROAA_TR_AVG4Q", "positive", _PCT2, "ROAA"), ("roaa_up", "ROAA tăng", "ROAA_TR_AVG4Q", "up", _PCT2, "ROAA")]
_EQUITY = ("equity_up", "Vốn chủ / tổng tài sản tăng", "EQUITY_TO_ASSET_AQ", "up", _PCT1, "Vốn chủ / tổng tài sản")
_MARGIN = ("margin_up", "Biên lợi nhuận ròng tăng", "NET_MARGIN_TR", "up", _PCT1, "Biên lợi nhuận ròng")
HEALTH = {
    "bank": ("Điểm sức khỏe ngân hàng", _ROAA + [
        ("npl_down", "Tỷ lệ nợ xấu giảm", "BAD_LOANS_RATIO_AQ", "down", _PCT2, "Nợ xấu"),
        ("overdue_down", "Tỷ lệ nợ quá hạn giảm", "OVERDUE_LOANS_RATIO_AQ", "down", _PCT2, "Nợ quá hạn"),
        ("coverage_up", "Bao phủ nợ xấu tăng", "PROVISION_BAD_LOANS_AQ", "up", _PCT0, "Bao phủ nợ xấu"),
        ("nim_up", "NIM tăng", "NET_INTEREST_MARGIN_TR_AVG5Q", "up", _PCT2, "NIM"), _EQUITY], False),
    "securities": ("Điểm sức khỏe công ty chứng khoán", _ROAA + [
        _MARGIN, _EQUITY, ("loans_down", "Cho vay / vốn chủ giảm", "LOANS_TO_EQUITY_AQ", "down", _TIMES, "Cho vay / vốn chủ")], True),
    "insurance": ("Điểm sức khỏe bảo hiểm", _ROAA + [
        ("combined_down", "Tỷ lệ kết hợp giảm", "COMBINED_RATIO_TR", "down", _PCT1, "Tỷ lệ kết hợp"), _MARGIN, _EQUITY], True),
}


def _quarter(iso: str) -> str:
    return f"Q{(int(iso[5:7]) + 2) // 3}/{iso[:4]}"


def _bank_note_criteria(bank: dict[str, dict[str, tuple[str, str]]]) -> list[dict]:
    """CASA up and group-2 share down, latest quarter against the same quarter a year before, from bank_ratio_rows: Vietcap's
    notes, or the owner's entered figures where a quarter was entered; each side names its source."""
    out = []
    for id_, label, key, rule, name in (("casa_up", "CASA tăng", "casa", "up", "CASA"), ("group2_down", "Tỷ lệ nợ nhóm 2 giảm", "group2_ratio", "down", "Nợ nhóm 2")):
        pairs = [q for q in sorted(bank, reverse=True) if key in bank[q] and key in bank.get(f"{int(q[:4]) - 1}{q[4:]}", {})]
        if not pairs:
            latest = max((q for q in bank if key in bank[q]), default=max(bank))
            out.append(_criterion(id_, label, None, f"Cần số của cùng quý năm trước (Q{latest[-1]}/{int(latest[:4]) - 1}): Vietcap chưa có, chưa nhập tay"))
            continue
        q = pairs[0]
        (a, source_a), (b, source_b) = bank[q][key], bank[f"{int(q[:4]) - 1}{q[4:]}"][key]
        a, b = Decimal(a), Decimal(b)
        x, y = (_pct(a), _pct(b)) if _pct(a) != _pct(b) or a == b else (_pct(a, 2), _pct(b, 2))
        when = f"Q{q[-1]}/{int(q[:4]) - 1}"
        detail = f"{name} {x} so với {y} {when} ({source_a})" if source_a == source_b else f"{name} {x} ({source_a}) so với {y} {when} ({source_b})"
        out.append(_criterion(id_, label, a > b if rule == "up" else a < b, detail))
    return out


def _health(ratios: dict, share_issues: list[dict] | None, bank: dict | None = None) -> dict:
    title, criteria, with_issues = HEALTH[ratios["kind"]]
    quarters = ratios["quarters"]
    codes = {c[2] for c in criteria}

    def complete(q: str) -> bool:
        return codes <= set(quarters[q]) and codes <= set(quarters.get(f"{int(q[:4]) - 1}{q[4:]}", {}))
    # A quarter VNDirect has only partly published yet would leave criteria unevaluated: use the latest complete pair instead.
    latest = max((q for q in quarters if complete(q)), default=max(quarters))
    before_key = f"{int(latest[:4]) - 1}{latest[4:]}"
    now, before = quarters[latest], quarters.get(before_key, {})
    out = []
    for id_, label, code, rule, fmt, name in criteria:
        if code not in now or (rule != "positive" and code not in before):
            out.append(_criterion(id_, label, None, f"Thiếu {name} {_quarter(latest if code not in now else before_key)}"))
            continue
        a = Decimal(now[code])
        if rule == "positive":
            out.append(_criterion(id_, label, a > 0, f"{name} {fmt(a)}"))
            continue
        b = Decimal(before[code])
        x, y = (fmt(a), fmt(b)) if fmt(a) != fmt(b) or a == b else (fmt(a, 3), fmt(b, 3))
        out.append(_criterion(id_, label, a > b if rule == "up" else a < b, f"{name} {x} so với {y} cùng kỳ"))
    if with_issues:
        label = "Không phát hành cổ phiếu huy động vốn"
        since = (date.fromisoformat(latest) - timedelta(days=365)).isoformat()
        if share_issues is None:
            out.append(_criterion("no_issue", label, None, "Chưa có số liệu phát hành cổ phiếu (chờ lần cập nhật báo cáo sau)"))
        else:
            kinds = {i["kind"] for i in share_issues if since < i["date"] <= latest}
            out.append(_criterion("no_issue", label, False if "raise" in kinds else None if "other" in kinds else True,
                                  "Có đợt huy động vốn bằng cổ phiếu trong 12 tháng (quyền mua, riêng lẻ hoặc ESOP)" if "raise" in kinds
                                  else "Có đợt phát hành không rõ loại trong 12 tháng" if "other" in kinds
                                  else "Không có đợt huy động vốn bằng cổ phiếu trong 12 tháng (cổ phiếu thưởng, cổ tức bằng cổ phiếu không tính)"))
    if bank:
        out.extend(_bank_note_criteria(bank))
    evaluated = [c for c in out if c["passed"] is not None]
    score = sum(1 for c in evaluated if c["passed"])
    return {"kind": "health", "title": title, "year": f"{_quarter(latest)} so với {_quarter(before_key)}",
            "score": score, "evaluated": len(evaluated), "level": _level(score, len(evaluated), len(out)), "criteria": out}


def _contingent_sign(statements: dict) -> dict:
    """A bank's contingent liabilities (guarantees off the balance sheet) against its gross loans, the latest quarter with both against
    the same quarter a year before, from VNDirect's stored statements."""
    label = "Bảo lãnh ngoại bảng tăng nhanh hơn dư nợ"
    quarters = statements.get("quarters") or {}

    def pair(q: str) -> tuple[Decimal, Decimal] | None:
        row = quarters.get(q) or {}
        return (Decimal(row["offbal_contingent"]), Decimal(row["loans_gross"])) if "offbal_contingent" in row and "loans_gross" in row else None
    latest = max((q for q in quarters if pair(q)), default=None)
    ago = f"{int(latest[:4]) - 1}{latest[4:]}" if latest else None
    if latest is None or pair(ago) is None:
        return {"id": "contingent_outpace_loans", "label": label, "flag": None,
                "detail": "Cần nghĩa vụ nợ tiềm ẩn và dư nợ cho vay của cùng quý năm trước (có sau lần đồng bộ báo cáo tới)"}
    (c, loans), (c0, loans0) = pair(latest), pair(ago)
    name = lambda q: f"Q{q[-1]}/{q[:4]}"  # noqa: E731
    if c0 <= 0 or loans0 <= 0 or loans <= 0:
        return {"id": "contingent_outpace_loans", "label": label, "flag": None,
                "detail": f"{name(ago)}: nghĩa vụ nợ tiềm ẩn {_bn(c0)}, dư nợ {_bn(loans0)}; không tính được tốc độ tăng"}
    grew, loans_grew, share = c / c0 - 1, loans / loans0 - 1, c / loans
    return {"id": "contingent_outpace_loans", "label": label, "flag": grew - loans_grew >= CONTINGENT_GAP and share >= CONTINGENT_SHARE,
            "rule": f"nghĩa vụ nợ tiềm ẩn (bảo lãnh ngoại bảng) tăng nhanh hơn dư nợ cho vay từ {_num(CONTINGENT_GAP * 100, 0)} điểm % so với "
                    f"cùng quý năm trước, khi đã bằng từ {_num(CONTINGENT_SHARE * 100, 0)}% dư nợ",
            "detail": f"{name(latest)}: nghĩa vụ nợ tiềm ẩn {_bn(c)} ({_pct(share)} dư nợ), {'tăng' if grew >= 0 else 'giảm'} {_pct(abs(grew))} so với "
                      f"{name(ago)}; dư nợ cho vay {'tăng' if loans_grew >= 0 else 'giảm'} {_pct(abs(loans_grew))}"}


COOKIE_SHARE = Decimal("0.20")  # owner, 13/12/2026: the reserve beyond bad loans moved by 20% of the four quarters' profit before tax, either way


def _cookie_sign(statements: dict | None, bank: dict | None) -> dict:
    """Hộp bánh dự phòng (Behind the Numbers buổi 4: VCB 2021 raised its loan reserve 6.733 tỷ against 891 tỷ more bad loans): the reserve
    beyond groups 3–5, the latest quarter against the same quarter a year before, against the four quarters' profit before tax. A
    write-off takes the same amount off both, so it leaves the cushion where it was."""
    id_, label = "cookie_jar", "Hộp bánh dự phòng (Cookie Jar)"
    quarters = (statements or {}).get("quarters") or {}
    bank = bank or {}

    def reserve(q: str) -> Decimal | None:
        v = (quarters.get(q) or {}).get("loan_reserve")
        return -Decimal(v) if v not in (None, "") else None

    def bad(q: str) -> tuple[Decimal, str] | None:
        v = (bank.get(q) or {}).get("bad_loans")
        return (Decimal(v[0]), v[1]) if v else None
    latest = max((q for q in quarters if reserve(q) is not None and bad(q)), default=None)
    if latest is None:
        return {"id": id_, "label": label, "flag": None, "detail": "Chưa có quý nào có cả dự phòng cho vay và nợ xấu nhóm 3–5"}
    ago = f"{int(latest[:4]) - 1}{latest[4:]}"
    lacking = ([] if reserve(ago) is not None else ["dự phòng cho vay"]) + ([] if bad(ago) else ["nợ xấu nhóm 3–5"])
    if lacking:
        return {"id": id_, "label": label, "flag": None,
                "detail": f"Thiếu {' và '.join(lacking)} {_qname(ago)}" + (" (thuyết minh Vietcap hoặc số nhập tay)" if bad(ago) is None else "")}
    keys = _quarters_back(latest, 4)
    gaps = [k for k in keys if _q(quarters, k, "pbt") is None]
    if gaps:
        return {"id": id_, "label": label, "flag": None, "detail": "Thiếu lợi nhuận trước thuế " + ", ".join(_qname(k) for k in gaps)}
    pbt = sum((_q(quarters, k, "pbt") for k in keys), Decimal(0))
    span = f"{_qname(keys[0])}–{_qname(keys[-1])}"
    if pbt <= 0:
        return {"id": id_, "label": label, "flag": None, "detail": f"{span}: lợi nhuận trước thuế 4 quý không dương ({_bn(pbt)})"}
    (now_bad, source), (ago_bad, _) = bad(latest), bad(ago)
    now, before = reserve(latest) - now_bad, reserve(ago) - ago_bad
    change = now - before
    share = abs(change) / pbt
    big = share >= COOKIE_SHARE
    detail = (f"{_qname(latest)} so với {_qname(ago)}: dự phòng cho vay {_bn(reserve(latest))}, nợ xấu nhóm 3–5 {_bn(now_bad)} ({source})"
              + (f", bao phủ {_pct(reserve(latest) / now_bad)}" if now_bad > 0 else "")
              + f"; phần dự phòng vượt nợ xấu {_bn(now)} so với {_bn(before)}, {'tăng' if change >= 0 else 'giảm'} {_bn(abs(change))}, bằng "
              f"{_pct(share)} lợi nhuận trước thuế 4 quý {_bn(pbt)}")
    if big and change > 0 and now > 0:
        flag, detail = True, detail + ": nạp hộp, lợi nhuận được cất đi"
    elif big and change < 0 and before > 0:
        flag, detail = True, detail + ": rút hộp, lợi nhuận được đỡ bằng dự phòng đã cất"
    else:
        flag = False
        if big and change < 0:
            detail += "; đầu kỳ dự phòng chưa vượt nợ xấu nên không có hộp để rút"
    return {"id": id_, "label": label, "flag": flag,
            "rule": f"phần dự phòng cho vay vượt nợ xấu nhóm 3–5 tăng hoặc giảm từ {_num(COOKIE_SHARE * 100, 0)}% lợi nhuận trước thuế 4 quý, so với "
                    "cùng quý năm trước: trích dư để cất lợi nhuận (nạp hộp) hay trích ít đi khi đã có phần dư (rút hộp); xóa nợ bằng dự phòng không "
                    "làm đổi phần này. Đọc thuyết minh dự phòng và nợ theo nhóm",
            "detail": detail}


def _pages(pages: list[int]) -> str:
    return f"{pages[0]}–{pages[-1]}" if len(pages) > 1 and pages == list(range(pages[0], pages[-1] + 1)) else ", ".join(map(str, pages))


def _legal_sign(legal: dict) -> dict:
    """Tranh chấp, kiện tụng (owner, 11/12/2026): the sentences of the newest stored statement's commitments note that name a dispute or a
    lawsuit (market/indirect_notes.legal_matters), quoted as read. Either side of the case: the company may be the one suing."""
    label = "Tranh chấp, kiện tụng trong thuyết minh tiềm tàng"
    doc = legal.get("document")
    if not doc:
        return {"id": "legal_matters", "label": label, "flag": None,
                "detail": "Chưa có BCTC có mục cam kết, nợ tiềm tàng trong kho văn bản (báo cáo quý thường lược mục này)"}
    day = doc.get("ngay") or ""
    where = f"{doc.get('tieu_de')}{f' ({day[8:10]}/{day[5:7]}/{day[:4]})' if len(day) == 10 else ''}, trang {_pages(doc.get('pages') or [])}"
    matches = legal.get("matches") or []
    return {"id": "legal_matters", "label": label, "flag": bool(matches),
            "rule": "mục cam kết, nợ tiềm tàng của BCTC mới nhất có mục này nêu tranh chấp, kiện tụng, tòa án hay trọng tài; công ty có thể là "
                    "bên kiện hoặc bị kiện, đọc câu trích và bản gốc",
            "detail": f"{where}: " + (" ".join(f"“{m}”" for m in matches) if matches else "không nêu tranh chấp, kiện tụng")}


def _supply_sign(supply: dict) -> dict:
    """Nợ tài trợ chuỗi cung ứng ngoài dòng vay (owner, 18/12/2026; CGBA buổi 5 mục 5.5, TNT's 4.000 tỷ of deferred LCs): the lines of the
    newest stored statement that name a deferred LC, UPAS or factoring payable beside an amount (market/indirect_notes.supply_finance),
    quoted as read and never added to the debt: OCR may misread the figures."""
    label = "Nợ tài trợ chuỗi cung ứng ngoài dòng vay"
    doc = supply.get("document")
    if not doc:
        return {"id": "supply_chain_debt", "label": label, "flag": None, "detail": "Chưa có BCTC trong kho văn bản"}
    day = doc.get("ngay") or ""
    where = f"{doc.get('tieu_de')}{f' ({day[8:10]}/{day[5:7]}/{day[:4]})' if len(day) == 10 else ''}"
    matches = supply.get("matches") or []
    if not matches:
        return {"id": "supply_chain_debt", "label": label, "flag": False,
                "detail": f"{where}: không nêu thư tín dụng trả chậm, UPAS hay bao thanh toán kèm số tiền"}
    return {"id": "supply_chain_debt", "label": label, "flag": True,
            "rule": "BCTC mới nhất ghi thư tín dụng (L/C) trả chậm, UPAS hay phải trả bao thanh toán kèm số tiền: ngân hàng đã trả thay và tính "
                    "lãi, nên đó là nợ chịu lãi dù nằm ở phải trả người bán hay phải trả khác chứ không ở dòng vay; WACC và nợ ròng chưa cộng "
                    "khoản này vì số đọc bằng OCR có thể sai, đọc bản gốc",
            "detail": f"{where}, trang {_pages(doc.get('pages') or [])}: " + " ".join(f"“{m}”" for m in matches)}


Q4_GAP = Decimal("0.10")  # owner, 13/12/2026: the fourth quarter's share of revenue 10 points above its own median of the 5 years before
Q4_PAST, Q4_MIN_PAST = 5, 3


def _q(quarters: dict, key: str, line: str) -> Decimal | None:
    v = (quarters.get(key) or {}).get(line)
    return Decimal(v) if v not in (None, "") else None


def _four(quarters: dict, y: int, line: str, positive: bool = False) -> list[Decimal] | None:
    values = [_q(quarters, f"{y}-Q{i}", line) for i in range(1, 5)]
    if None in values or (positive and min(values) <= 0):
        return None
    return values


def _latest_full(quarters: dict, line: str, positive: bool = False) -> int | None:
    years = sorted({int(k[:4]) for k in quarters if k[:4].isdigit()}, reverse=True)
    return next((y for y in years if _four(quarters, y, line, positive)), None)


def _q4_revenue_sign(quarters: dict) -> dict:
    """Doanh thu dồn vào quý 4 (owner, 13/12/2026; the lesson's company X invoicing 100 tỷ on 31/12): the fourth quarter's share of the
    latest full year's revenue against the ticker's own median share of the years before."""
    label = "Doanh thu dồn vào quý 4"
    y = _latest_full(quarters, "revenue", positive=True)
    if y is None:
        return {"id": "q4_revenue", "label": label, "flag": None, "detail": "Chưa có năm nào đủ doanh thu dương của 4 quý"}
    revs = _four(quarters, y, "revenue", positive=True)
    share = revs[3] / sum(revs)
    past = {p: r[3] / sum(r) for p in range(y - Q4_PAST, y) if (r := _four(quarters, p, "revenue", positive=True))}
    if len(past) < Q4_MIN_PAST:
        return {"id": "q4_revenue", "label": label, "flag": None,
                "detail": f"Cần doanh thu đủ 4 quý của ít nhất {Q4_MIN_PAST} trong {Q4_PAST} năm trước năm {y}"}
    shares = sorted(past.values())
    mid = len(shares) // 2
    median = shares[mid] if len(shares) % 2 else (shares[mid - 1] + shares[mid]) / 2
    detail = (f"Năm {y}: doanh thu quý 4 {_bn(revs[3])} ({_pct(share)} cả năm {_bn(sum(revs))}); trung vị {Q4_PAST} năm trước {_pct(median)} ("
              + ", ".join(f"{p}: {_pct(s)}" for p, s in sorted(past.items())) + ")")
    ar, ar3 = _q(quarters, f"{y}-Q4", "ar_customers"), _q(quarters, f"{y}-Q3", "ar_customers")
    if ar is not None and ar3 is not None:
        detail += f". Phải thu khách hàng cuối năm {_bn(ar)}, cuối quý 3 {_bn(ar3)}"
    return {"id": "q4_revenue", "label": label, "flag": share - median >= Q4_GAP,
            "rule": f"tỷ trọng doanh thu quý 4 trong cả năm cao hơn trung vị tỷ trọng quý 4 của chính mã trong {Q4_PAST} năm trước từ "
                    f"{_num(Q4_GAP * 100, 0)} điểm % trở lên (cần ít nhất {Q4_MIN_PAST} năm đủ 4 quý); doanh thu ghi dồn cuối năm chưa thu tiền "
                    "thường làm phải thu khách hàng cuối năm tăng",
            "detail": detail}


def _gain(x: Decimal) -> str:
    return f"{'lỗ' if x < 0 else 'lãi'} {_bn(abs(x))}"


def _q4_rescue_sign(quarters: dict) -> dict:
    """Quý 4 cứu cả năm (owner, 13/12/2026; YEG 2021 in the lesson): three quarters of losses in all, a profit for the year."""
    label = "Quý 4 cứu cả năm"
    y = _latest_full(quarters, "npat")
    if y is None:
        return {"id": "q4_rescue", "label": label, "flag": None, "detail": "Chưa có năm nào đủ lợi nhuận sau thuế của 4 quý"}
    p = _four(quarters, y, "npat")
    nine, year = sum(p[:3]), sum(p)
    if not (nine < 0 < year):
        return {"id": "q4_rescue", "label": label, "flag": False, "detail": f"Năm {y}: 9 tháng {_gain(nine)}, cả năm {_gain(year)}"}
    detail = f"Năm {y}: 9 tháng {_gain(nine)}, quý 4 {_gain(p[3])}, cả năm {_gain(year)}"
    parts = [(name, _q(quarters, f"{y}-Q4", line)) for name, line in (("thu nhập tài chính", "fin_income"), ("lợi nhuận khác", "other_profit"),
                                                                       ("LNTT", "pbt"))]
    if any(v is not None for _, v in parts):
        detail += ". Quý 4: " + ", ".join(f"{name} {_bn(v)}" for name, v in parts if v is not None)
    other, other3 = _q(quarters, f"{y}-Q4", "other_receivables"), _q(quarters, f"{y}-Q3", "other_receivables")
    if other is not None and other3 is not None:
        detail += f"; phải thu khác cuối năm {_bn(other)}, cuối quý 3 {_bn(other3)}"
    return {"id": "q4_rescue", "label": label, "flag": True,
            "rule": "tổng lợi nhuận sau thuế ba quý đầu âm mà cả năm dương; xem lãi quý 4 đến từ đâu (thu nhập tài chính, lợi nhuận khác) và "
                    "đã thu tiền chưa (phải thu khác cuối năm)",
            "detail": detail}


def _quarter_spike_sign(quarters: dict) -> dict:
    """Lợi nhuận quý đột biến (owner, 16/12/2026; CGBA 4.1 review of the high multiples): the latest quarter's parent profit above the whole
    previous year's (its four stored quarters added up), and where that quarter's profit came from."""
    label = "Lợi nhuận quý đột biến"
    keys = sorted(k for k in quarters if _q(quarters, k, "npat_parent") is not None)
    if not keys:
        return {"id": "quarter_spike", "label": label, "flag": None, "detail": "Chưa có lợi nhuận sau thuế công ty mẹ theo quý"}
    latest = keys[-1]
    year, n = int(latest[:4]), latest[-1]
    before = _four(quarters, year - 1, "npat_parent")
    if before is None:
        return {"id": "quarter_spike", "label": label, "flag": None, "detail": f"Chưa đủ 4 quý của năm {year - 1}"}
    prior, now = sum(before), _q(quarters, latest, "npat_parent")
    if prior <= 0:
        return {"id": "quarter_spike", "label": label, "flag": None, "detail": f"Năm {year - 1} không lãi: không so được"}
    head = f"Quý {n}/{year} {_gain(now)}, bằng {_num(now / prior, 2)} lần cả năm {year - 1} ({_gain(prior)})"
    if now <= prior:
        return {"id": "quarter_spike", "label": label, "flag": False, "detail": head}
    parts = [(name, _q(quarters, latest, line)) for name, line in (("thu nhập tài chính", "fin_income"), ("lợi nhuận khác", "other_profit"),
                                                                   ("LNTT", "pbt"))]
    if any(v is not None for _, v in parts):
        head += ". Quý đó: " + ", ".join(f"{name} {_bn(v)}" for name, v in parts if v is not None)
    return {"id": "quarter_spike", "label": label, "flag": True,
            "rule": "lợi nhuận sau thuế công ty mẹ của quý mới nhất lớn hơn cả năm trước cộng lại: đối chiếu báo cáo xem lãi đến từ hoạt động "
                    "chính hay khoản một lần (thu nhập tài chính, lợi nhuận khác, đánh giá lại), và số của nguồn có đúng không",
            "detail": head}


PROGRESS_SHARE = Decimal("0.20")  # owner, 13/12/2026: HBC 2019–2025 stood at 23–51% of revenue; no HOSE ticker reached 10% in 2025
PROGRESS_SINCE = 17  # the statements' LINES_VERSION that brought the progress lines


def _progress_sign(record: dict) -> dict:
    """Phải thu theo tiến độ hợp đồng xây dựng lớn (owner, 13/12/2026; HBC against CTD in the lesson): revenue booked on the contractor's
    own estimate of progress, before the client signs off, against the latest year's revenue."""
    label = "Phải thu theo tiến độ hợp đồng xây dựng lớn"
    if (record.get("lines_version") or 1) < PROGRESS_SINCE:
        return {"id": "progress_receivable", "label": label, "flag": None,
                "detail": "Chưa đồng bộ dòng phải thu theo tiến độ (có sau lượt 20:00 lấy lại lịch sử của mã)"}
    years = record.get("years") or {}
    y = max((k for k, row in years.items() if row.get("revenue") not in (None, "") and Decimal(row["revenue"]) > 0), default=None)
    if y is None:
        return {"id": "progress_receivable", "label": label, "flag": None, "detail": "Chưa có năm nào có doanh thu dương"}
    row = years[y]
    value = lambda r, k: Decimal(r[k]) if r.get(k) not in (None, "") else None  # noqa: E731
    progress, revenue = value(row, "progress_receivable"), Decimal(row["revenue"])
    if not progress:
        return {"id": "progress_receivable", "label": label, "flag": False,
                "detail": f"Năm {y}: không có phải thu theo tiến độ hợp đồng xây dựng"}
    share = progress / revenue
    detail = f"Năm {y}: phải thu theo tiến độ {_bn(progress)} ({_pct(share)} doanh thu {_bn(revenue)}"
    before = years.get(str(int(y) - 1)) or {}
    p0, r0 = value(before, "progress_receivable"), value(before, "revenue")
    if p0 is not None and r0 and r0 > 0:
        detail += f"; năm {int(y) - 1} {_pct(p0 / r0)}"
    detail += ")"
    for name, key in (("phải trả theo tiến độ", "progress_payable"), ("dòng tiền kinh doanh", "cfo"), ("vay ngắn hạn", "st_debt")):
        if (v := value(row, key)) is not None:
            detail += f"; {name} {_bn(v)}"
    return {"id": "progress_receivable", "label": label, "flag": share >= PROGRESS_SHARE,
            "rule": f"phải thu theo tiến độ kế hoạch hợp đồng xây dựng cuối năm từ {_num(PROGRESS_SHARE * 100, 0)}% doanh thu năm: doanh thu ghi theo "
                    "tiến độ nhà thầu tự ước tính, chưa có nghiệm thu A-B của chủ đầu tư; xem cùng dòng tiền kinh doanh và vay ngắn hạn",
            "detail": detail}


DIVEST_SHARE = Decimal("0.20")  # owner, 13/12/2026: gains from investing (less associates) at least a fifth of profit before tax, last four quarters
DIVEST_CASH = Decimal("0.50")  # owner, 13/12/2026: cash back from investing below half that gain
DIVEST_SINCE = 18  # the statements' LINES_VERSION that brought the investing lines
DIVEST_LINES = (("invest_gain", "lãi, lỗ từ hoạt động đầu tư"), ("associates", "lãi công ty liên kết"), ("equity_back", "tiền thu hồi góp vốn"),
                ("asset_sale_cash", "tiền thanh lý tài sản"), ("interest_received", "tiền lãi và cổ tức nhận"), ("pbt", "lợi nhuận trước thuế"))


def _qname(key: str) -> str:
    return f"Q{key[-1]}/{key[:4]}"


def _quarters_back(key: str, n: int) -> list[str]:
    k = int(key[:4]) * 4 + int(key[-1]) - 1
    return [f"{(k - i) // 4}-Q{(k - i) % 4 + 1}" for i in range(n - 1, -1, -1)]


def _divest_sign(record: dict) -> dict:
    """Lãi đầu tư không về tiền (owner, 13/12/2026; KDH's 874,7 tỷ on losing control of Bình Trưng Mới in Q2/2026): over the last four
    quarters, the gain from investing activities the indirect cash flow takes out of profit, less the associates' share, against the
    cash those investments brought back."""
    id_, label = "divest_gain_no_cash", "Lãi đầu tư không về tiền"
    if (record.get("lines_version") or 1) < DIVEST_SINCE:
        return {"id": id_, "label": label, "flag": None,
                "detail": "Chưa đồng bộ dòng lãi từ hoạt động đầu tư (có sau lượt 20:00 lấy lại lịch sử của mã)"}
    quarters = record.get("quarters") or {}
    latest = max((k for k, row in quarters.items() if row.get("invest_gain") not in (None, "")), default=None)
    if latest is None:
        return {"id": id_, "label": label, "flag": None, "detail": "Chưa có quý nào có lãi, lỗ từ hoạt động đầu tư"}
    keys = _quarters_back(latest, 4)
    missing = [f"{name} {_qname(k)}" for k in keys for line, name in DIVEST_LINES if _q(quarters, k, line) is None]
    if missing:
        return {"id": id_, "label": label, "flag": None, "detail": "Thiếu " + ", ".join(missing)}
    total = {line: sum((_q(quarters, k, line) for k in keys), Decimal(0)) for line, _ in DIVEST_LINES}
    span = f"{_qname(keys[0])}–{_qname(keys[-1])}"
    if total["pbt"] <= 0:
        return {"id": id_, "label": label, "flag": None, "detail": f"{span}: lợi nhuận trước thuế 4 quý không dương ({_bn(total['pbt'])})"}
    booked = -total["invest_gain"]
    gain = booked - total["associates"]
    cash = total["equity_back"] + total["asset_sale_cash"] + total["interest_received"]
    top = max(keys, key=lambda k: -_q(quarters, k, "invest_gain"))
    detail = (f"{span}: lãi từ hoạt động đầu tư trên lưu chuyển tiền tệ {_bn(booked)}, trừ lãi công ty liên kết {_bn(total['associates'])} "
              f"còn {_bn(gain)} ({_pct(gain / total['pbt'])} lợi nhuận trước thuế {_bn(total['pbt'])}); tiền thu về từ đầu tư {_bn(cash)} "
              f"(thu hồi góp vốn {_bn(total['equity_back'])}, thanh lý tài sản {_bn(total['asset_sale_cash'])}, lãi và cổ tức nhận "
              f"{_bn(total['interest_received'])}). Quý lớn nhất {_qname(top)}: {_bn(-_q(quarters, top, 'invest_gain'))}")
    return {"id": id_, "label": label, "flag": gain >= DIVEST_SHARE * total["pbt"] and cash < DIVEST_CASH * gain,
            "rule": f"4 quý gần nhất: lãi từ hoạt động đầu tư (trừ lãi công ty liên kết) từ {_num(DIVEST_SHARE * 100, 0)}% lợi nhuận trước thuế mà "
                    f"tiền thu về từ đầu tư (thu hồi góp vốn, thanh lý tài sản, lãi và cổ tức nhận) dưới {_num(DIVEST_CASH * 100, 0)}% phần lãi đó: "
                    "thường là lãi thoái vốn, mất quyền kiểm soát công ty con hay đánh giá lại khoản đầu tư, ghi lãi mà không có tiền; đọc "
                    "thuyết minh",
            "detail": detail}


OTHER_INCOME_SHARE = Decimal("0.20")  # owner, 14/12/2026: other income of the last four quarters at least a fifth of profit before tax
OTHER_INCOME_FLOOR = Decimal(10) * BN
OTHER_INCOME_SINCE = 20  # the statements' LINES_VERSION that brought other income and other expense


def _other_income_sign(record: dict) -> dict:
    """Thu nhập khác bất thường lớn (owner, 14/12/2026, after /dautu-ma KDH: 129,4 tỷ of contract termination compensation in Q3/2026 and
    285,2 tỷ of bargain purchase gain in Q1): over the last four quarters, other income before other expenses against profit before tax."""
    id_, label = "other_income_large", "Thu nhập khác bất thường lớn"
    if (record.get("lines_version") or 1) < OTHER_INCOME_SINCE:
        return {"id": id_, "label": label, "flag": None,
                "detail": "Chưa đồng bộ dòng thu nhập khác (có sau lượt 20:00 lấy lại lịch sử của mã)"}
    quarters = record.get("quarters") or {}
    latest = max((k for k, row in quarters.items() if row.get("other_income") not in (None, "")), default=None)
    if latest is None:
        return {"id": id_, "label": label, "flag": None, "detail": "Chưa có quý nào có thu nhập khác"}
    keys = _quarters_back(latest, 4)
    missing = [f"{name} {_qname(k)}" for k in keys for line, name in (("other_income", "thu nhập khác"), ("pbt", "lợi nhuận trước thuế"))
               if _q(quarters, k, line) is None]
    if missing:
        return {"id": id_, "label": label, "flag": None, "detail": "Thiếu " + ", ".join(missing)}
    income = sum((_q(quarters, k, "other_income") for k in keys), Decimal(0))
    pbt = sum((_q(quarters, k, "pbt") for k in keys), Decimal(0))
    span = f"{_qname(keys[0])}–{_qname(keys[-1])}"
    rule = (f"4 quý gần nhất: thu nhập khác (số gộp, trước chi phí khác) từ {_num(OTHER_INCOME_FLOOR / BN, 0)} tỷ và từ "
            f"{_num(OTHER_INCOME_SHARE * 100, 0)}% lợi nhuận trước thuế: bồi thường, phạt hợp đồng, lãi mua rẻ, thanh lý tài sản, xóa nợ phải "
            "trả… thường là khoản một lần, không lặp lại, nên lợi nhuận và P/E dựa vào đó không bền; đọc thuyết minh thu nhập và chi phí khác "
            "xem khoản gì, bên nào trả và đã thu tiền chưa")
    if income < OTHER_INCOME_FLOOR:
        return {"id": id_, "label": label, "flag": False, "rule": rule,
                "detail": f"{span}: thu nhập khác {_bn(income)}, dưới {_num(OTHER_INCOME_FLOOR / BN, 0)} tỷ"}
    if pbt <= 0:
        return {"id": id_, "label": label, "flag": None, "detail": f"{span}: lợi nhuận trước thuế 4 quý không dương ({_bn(pbt)})"}
    detail = f"{span}: thu nhập khác {_bn(income)}, bằng {_pct(income / pbt)} lợi nhuận trước thuế {_bn(pbt)}"
    expense = [_q(quarters, k, "other_expense") for k in keys]
    net = [_q(quarters, k, "other_profit") for k in keys]
    if None not in expense and None not in net:
        detail += f"; chi phí khác {_bn(sum(expense, Decimal(0)))}, lợi nhuận khác {_bn(sum(net, Decimal(0)))}"
    top = max(keys, key=lambda k: _q(quarters, k, "other_income"))
    top_pbt = _q(quarters, top, "pbt")
    detail += (f". Quý lớn nhất {_qname(top)}: thu nhập khác {_bn(_q(quarters, top, 'other_income'))}"
               + (f" ({_pct(_q(quarters, top, 'other_income') / top_pbt)} lợi nhuận trước thuế quý)" if top_pbt > 0 else " (quý lỗ trước thuế)"))
    return {"id": id_, "label": label, "flag": income >= OTHER_INCOME_SHARE * pbt, "rule": rule, "detail": detail}


BATH_SHARE = Decimal("0.05")  # owner, 13/12/2026: lợi nhuận khác lost at least 5% of the previous year-end's total assets, loss or not that year
BATH_YEARS = 5


def _bath_sign(record: dict) -> dict:
    """Năm gột rửa (Behind the Numbers buổi 4: THACO wrote off HNG's 2.400 tỷ of orchard conversion costs in 2022): within the last five
    fiscal years, a year whose other income and expenses lost a large slice of the assets, a one-off write-off that leaves later years
    against a cleaned base. Only the annual statements' lines are read; a write-off booked in cost of sales or admin is not seen."""
    id_, label = "big_bath", "Năm gột rửa (Take a Big Bath)"
    years = record.get("years") or {}

    def line(y: int, name: str) -> Decimal | None:
        v = (years.get(str(y)) or {}).get(name)
        return Decimal(v) if v not in (None, "") else None
    last = max((int(k) for k, row in years.items() if k.isdigit() and row.get("other_profit") not in (None, "")), default=None)
    if last is None:
        return {"id": id_, "label": label, "flag": None, "detail": "Chưa có năm nào có lợi nhuận khác"}
    window = range(last - BATH_YEARS + 1, last + 1)
    shares, missing = {}, []
    for y in window:
        other, assets = line(y, "other_profit"), line(y - 1, "total_assets")
        if other is None:
            missing.append(f"lợi nhuận khác năm {y}")
        elif other < 0 and (assets is None or assets <= 0):
            missing.append(f"tổng tài sản cuối năm {y - 1}")
        elif other < 0:
            shares[y] = -other / assets
    baths = [y for y, s in shares.items() if s >= BATH_SHARE]
    rule = (f"{BATH_YEARS} năm gần nhất: một năm có lợi nhuận khác âm từ {_num(BATH_SHARE * 100, 0)}% tổng tài sản cuối năm trước, dù năm đó lãi "
            "hay lỗ: thường là xóa sổ, ghi giảm tài sản một lần (Take a Big Bath, như HNG 2022 xóa 2.400 tỷ chi phí chuyển đổi vườn cây khi "
            "đổi chủ); lợi nhuận các năm sau so với một nền đã dọn sạch; đọc thuyết minh chi phí khác. Khoản xóa sổ ghi qua giá vốn hay chi phí "
            "quản lý (dự phòng) không nằm ở dòng này")
    span = f"{window[0]}–{window[-1]}"
    if baths:
        top = max(baths, key=lambda y: shares[y])
        pbt = line(top, "pbt")
        after = [(y, line(y, "pbt")) for y in window if y > top]
        detail = (f"Năm {top}: lợi nhuận khác {_bn(line(top, 'other_profit'))}, bằng {_pct(shares[top])} tổng tài sản cuối {top - 1} "
                  f"({_bn(line(top - 1, 'total_assets'))}); lợi nhuận trước thuế năm đó "
                  + (_bn(pbt) if pbt is not None else "không có") + ".")
        if after:
            detail += " Lợi nhuận trước thuế các năm sau: " + " · ".join(f"{y} {_bn(p) if p is not None else 'không có'}" for y, p in after)
        others = [y for y in sorted(baths) if y != top]
        if others:
            detail += "; cũng là năm gột rửa: " + ", ".join(f"{y} ({_pct(shares[y])})" for y in others)
        return {"id": id_, "label": label, "flag": True, "rule": rule, "detail": detail}
    if missing:
        return {"id": id_, "label": label, "flag": None, "detail": "Thiếu " + ", ".join(missing)}
    if not shares:
        return {"id": id_, "label": label, "flag": False, "rule": rule, "detail": f"{span}: không năm nào lỗ khác"}
    top = max(shares, key=lambda y: shares[y])
    return {"id": id_, "label": label, "flag": False, "rule": rule,
            "detail": f"{span}: lỗ khác lớn nhất năm {top}, bằng {_pct(shares[top])} tổng tài sản cuối năm trước"}


UNPAID_SHARE = Decimal("0.50")  # owner, 14/12/2026: interest paid in cash under half the interest expense
UNPAID_FLOOR = Decimal(10) * BN  # a year with at least 10 tỷ of interest expense
UNPAID_YEARS = 5
UNPAID_SINCE = 19  # the statements' LINES_VERSION that brought interest paid and accrued expenses


def _unpaid_sign(record: dict) -> dict:
    """Lãi vay ghi nhận mà không trả (Behind the Numbers buổi 4: HAG paid 66 of 972 tỷ of interest in 2021 while 3.452 tỷ of interest
    payable piled up): within the last five fiscal years, a year whose interest paid in cash falls far short of the interest expense booked.
    Cash paid also holds capitalised interest, which the expense leaves out, so capitalising never makes the sign light."""
    id_, label = "interest_unpaid", "Lãi vay ghi nhận mà không trả"
    if (record.get("lines_version") or 1) < UNPAID_SINCE:
        return {"id": id_, "label": label, "flag": None,
                "detail": "Chưa đồng bộ dòng tiền lãi vay đã trả (có sau lượt 20:00 lấy lại lịch sử của mã)"}
    years = record.get("years") or {}

    def line(y: int, name: str) -> Decimal | None:
        v = (years.get(str(y)) or {}).get(name)
        return Decimal(v) if v not in (None, "") else None
    last = max((int(k) for k, row in years.items() if k.isdigit() and row.get("interest_paid") not in (None, "")), default=None)
    if last is None:
        return {"id": id_, "label": label, "flag": None, "detail": "Chưa có năm nào có tiền lãi vay đã trả"}
    window = range(last - UNPAID_YEARS + 1, last + 1)
    shares, missing = {}, []
    for y in window:
        interest, paid = line(y, "interest"), line(y, "interest_paid")
        if interest is None or interest < UNPAID_FLOOR:
            continue
        if paid is None:
            missing.append(f"tiền lãi vay đã trả năm {y}")
        else:
            shares[y] = abs(paid) / interest
    hits = [y for y, r in shares.items() if r < UNPAID_SHARE]
    rule = (f"{UNPAID_YEARS} năm gần nhất: một năm có chi phí lãi vay từ {_num(UNPAID_FLOOR / BN, 0)} tỷ mà tiền lãi vay đã trả dưới "
            f"{_num(UNPAID_SHARE * 100, 0)}% chi phí đó: lãi ghi vào kết quả kinh doanh nhưng không trả, dồn thành chi phí phải trả (như HAG "
            "2021 trả 66 trong 972 tỷ, lãi vay phải trả tích tụ 3.452 tỷ); nợ lãi không trả được thì khả năng sống sót là vấn đề thời gian. "
            "Đọc thuyết minh chi phí phải trả và các khoản vay quá hạn")
    span = f"{window[0]}–{window[-1]}"
    if hits:
        top = min(hits, key=lambda y: shares[y])
        parts = [line(top, k) for k in ("accrued_st", "accrued_lt", "st_debt", "lt_debt")]
        detail = (f"Năm {top}: chi phí lãi vay {_bn(line(top, 'interest'))}, tiền lãi vay đã trả {_bn(abs(line(top, 'interest_paid')))} "
                  f"({_pct(shares[top])}); cuối năm chi phí phải trả ngắn hạn {_bn(parts[0]) if parts[0] is not None else 'không có'}, "
                  f"dài hạn {_bn(parts[1]) if parts[1] is not None else 'không có'}; nợ vay "
                  + (_bn(parts[2] + parts[3]) if None not in parts[2:] else "không có"))
        others = [y for y in sorted(hits) if y != top]
        if others:
            detail += "; cũng bật: " + ", ".join(f"{y} ({_pct(shares[y])})" for y in others)
        return {"id": id_, "label": label, "flag": True, "rule": rule, "detail": detail}
    if missing:
        return {"id": id_, "label": label, "flag": None, "detail": "Thiếu " + ", ".join(missing)}
    if not shares:
        return {"id": id_, "label": label, "flag": False, "rule": rule,
                "detail": f"{span}: không năm nào chi phí lãi vay từ {_num(UNPAID_FLOOR / BN, 0)} tỷ"}
    top = min(shares, key=lambda y: shares[y])
    return {"id": id_, "label": label, "flag": False, "rule": rule, "detail": f"{span}: tỷ lệ trả lãi thấp nhất năm {top}, {_pct(shares[top])}"}


CAPITALISED_SHARE = Decimal("0.50")  # owner, 14/12/2026: interest paid beyond the expense at least half the profit before tax
CAPITALISED_FLOOR = Decimal(10) * BN


def _capitalised_sign(record: dict) -> dict:
    """Lãi vay vốn hoá lớn (owner, 14/12/2026, after /dautu-ma KDH: chi phí lãi vay 0 while 740–818 tỷ of interest was paid each year):
    within the last five fiscal years, a year whose interest paid in cash beyond the interest expense, an estimate of the interest
    capitalised into inventory or construction in progress, is large against the profit before tax."""
    id_, label = "interest_capitalised", "Lãi vay vốn hoá lớn"
    if (record.get("lines_version") or 1) < UNPAID_SINCE:
        return {"id": id_, "label": label, "flag": None,
                "detail": "Chưa đồng bộ dòng tiền lãi vay đã trả (có sau lượt 20:00 lấy lại lịch sử của mã)"}
    years = record.get("years") or {}

    def line(y: int, name: str) -> Decimal | None:
        v = (years.get(str(y)) or {}).get(name)
        return Decimal(v) if v not in (None, "") else None
    last = max((int(k) for k, row in years.items() if k.isdigit() and row.get("interest_paid") not in (None, "")), default=None)
    if last is None:
        return {"id": id_, "label": label, "flag": None, "detail": "Chưa có năm nào có tiền lãi vay đã trả"}
    window = range(last - UNPAID_YEARS + 1, last + 1)
    gaps, shares, missing = {}, {}, []
    for y in window:
        paid = line(y, "interest_paid")
        if paid is None or abs(paid) < CAPITALISED_FLOOR:
            continue
        interest = line(y, "interest")
        if interest is None:
            missing.append(f"chi phí lãi vay năm {y}")
            continue
        gap = abs(paid) - interest
        if gap < CAPITALISED_FLOOR:
            continue
        pbt = line(y, "pbt")
        if pbt is None:
            missing.append(f"lợi nhuận trước thuế năm {y}")
            continue
        gaps[y] = gap
        shares[y] = gap / pbt if pbt > 0 else None
    hits = [y for y, r in shares.items() if r is None or r >= CAPITALISED_SHARE]
    rule = (f"{UNPAID_YEARS} năm gần nhất: một năm có tiền lãi vay đã trả (dòng tiền) vượt chi phí lãi vay trên kết quả kinh doanh từ "
            f"{_num(CAPITALISED_FLOOR / BN, 0)} tỷ, và phần chênh lệch từ {_num(CAPITALISED_SHARE * 100, 0)}% lợi nhuận trước thuế (hoặc năm lỗ): "
            "lãi vay được vốn hoá vào hàng tồn kho, XDCB dở dang (VAS 16 cho phép với khoản vay cho dự án) thay vì ghi vào chi phí, nên lợi "
            "nhuận và khả năng trả lãi trông tốt hơn; chi phí này vào giá vốn khi bàn giao hoặc khấu hao khi đưa vào dùng. Số ước tính từ "
            "dòng tiền (tiền trả trong năm có thể gồm lãi dồn từ năm trước); đọc thuyết minh chi phí đi vay được vốn hoá")
    span = f"{window[0]}–{window[-1]}"
    hit_text = lambda y: f"{y} (lỗ)" if shares[y] is None else f"{y} ({_pct(shares[y])})"
    if hits:
        top = max(hits, key=lambda y: (shares[y] is None, shares[y] or 0, y))
        pbt = line(top, "pbt")
        detail = (f"Năm {top}: tiền lãi vay đã trả {_bn(abs(line(top, 'interest_paid')))}, chi phí lãi vay {_bn(line(top, 'interest'))}; "
                  f"phần chênh lệch (ước tính vốn hoá) {_bn(gaps[top])}, "
                  + (f"lợi nhuận trước thuế {_bn(pbt)} (lỗ)" if shares[top] is None
                     else f"bằng {_pct(shares[top])} lợi nhuận trước thuế {_bn(pbt)}"))
        held = [f"{name} {_bn(v)}" for name, v in (("hàng tồn kho", line(top, "inventory")), ("XDCB dở dang", line(top, "cip"))) if v is not None]
        if held:
            detail += "; cuối năm " + ", ".join(held)
        others = [y for y in sorted(hits) if y != top]
        if others:
            detail += "; cũng bật: " + ", ".join(hit_text(y) for y in others)
        return {"id": id_, "label": label, "flag": True, "rule": rule, "detail": detail}
    if missing:
        return {"id": id_, "label": label, "flag": None, "detail": "Thiếu " + ", ".join(missing)}
    if not shares:
        return {"id": id_, "label": label, "flag": False, "rule": rule,
                "detail": f"{span}: không năm nào tiền lãi vay đã trả vượt chi phí lãi vay từ {_num(CAPITALISED_FLOOR / BN, 0)} tỷ"}
    top = max(shares, key=lambda y: shares[y])
    return {"id": id_, "label": label, "flag": False, "rule": rule,
            "detail": f"{span}: phần chênh lệch lớn nhất năm {top}, {_pct(shares[top])} lợi nhuận trước thuế"}


REVAL_SHARE = Decimal("0.50")  # owner, 14/12/2026: net unrealised FVTPL revaluation at least half the profit before tax
AFS_SHARE = Decimal("0.10")  # owner, 14/12/2026: an AFS revaluation loss below the line from a tenth of the profit before tax
REVAL_YEARS = 4
REVAL_SINCE = 5  # the financial statements' FIN_LINES_VERSION that brought the securities firm's revaluation lines
REVAL_NEEDS = (("fvtpl_gain", "lãi FVTPL"), ("fvtpl_reval_up", "chênh lệch tăng đánh giá lại FVTPL"), ("fvtpl_loss", "lỗ FVTPL"),
               ("fvtpl_reval_down", "chênh lệch giảm đánh giá lại FVTPL"))


def _reval_years(statements: dict) -> tuple[dict | None, range | None, str | None]:
    """A securities firm's years and the window of the revaluation signs; a reason instead when they cannot be read."""
    if (statements.get("lines_version") or 1) < REVAL_SINCE:
        return None, None, "Chưa đồng bộ dòng đánh giá lại FVTPL, AFS (có sau lượt 20:00 lấy lại lịch sử của mã)"
    years = statements.get("years") or {}
    last = max((int(k) for k, row in years.items() if k.isdigit() and row.get("fvtpl_reval_up") not in (None, "")), default=None)
    if last is None:
        return None, None, "Chưa có năm nào có chênh lệch đánh giá lại FVTPL"
    return years, range(last - REVAL_YEARS + 1, last + 1), None


def _year_line(years: dict, y: int, name: str) -> Decimal | None:
    v = (years.get(str(y)) or {}).get(name)
    return Decimal(v) if v not in (None, "") else None


def _reval_profit_sign(statements: dict) -> dict:
    """Lãi đánh giá lại chiếm phần lớn lợi nhuận (Behind the Numbers buổi 4, mục 9): a securities firm whose profit before tax is mostly
    unrealised FVTPL revaluation, booked above the line without a sale."""
    id_, label = "fvtpl_reval_profit", "Lãi đánh giá lại chiếm phần lớn lợi nhuận"
    years, window, reason = _reval_years(statements)
    if reason:
        return {"id": id_, "label": label, "flag": None, "detail": reason}
    shares, nets, missing = {}, {}, []
    for y in window:
        pbt = _year_line(years, y, "pbt")
        if pbt is None:
            missing.append(f"lợi nhuận trước thuế năm {y}")
            continue
        if pbt <= 0:
            continue
        gone = [name for line, name in REVAL_NEEDS if _year_line(years, y, line) is None]
        if gone:
            missing.extend(f"{name} năm {y}" for name in gone)
            continue
        nets[y] = fvtpl_reval_net(years[str(y)])
        shares[y] = nets[y] / pbt
    hits = [y for y, r in shares.items() if r >= REVAL_SHARE]
    rule = (f"{REVAL_YEARS} năm gần nhất: lãi đánh giá lại FVTPL ròng (chênh lệch tăng trừ giảm, chưa thực hiện) từ "
            f"{_num(REVAL_SHARE * 100, 0)}% lợi nhuận trước thuế: lãi trên giấy của danh mục chưa bán, vào thẳng lợi nhuận, đảo chiều khi giá "
            "xuống; đọc thuyết minh danh mục FVTPL")
    span = f"{window[0]}–{window[-1]}"
    if hits:
        top = max(hits, key=lambda y: shares[y])
        f = years[str(top)]
        up = fvtpl_reval_net({**f, "fvtpl_reval_down": "0"})
        detail = (f"Năm {top}: lãi đánh giá lại FVTPL ròng {_bn(nets[top])} (tăng {_bn(up)}, giảm {_bn(up - nets[top])}), bằng "
                  f"{_pct(shares[top])} lợi nhuận trước thuế {_bn(_year_line(years, top, 'pbt'))}")
        others = [y for y in sorted(hits) if y != top]
        if others:
            detail += "; cũng bật: " + ", ".join(f"{y} ({_pct(shares[y])})" for y in others)
        return {"id": id_, "label": label, "flag": True, "rule": rule, "detail": detail}
    if missing:
        return {"id": id_, "label": label, "flag": None, "detail": "Thiếu " + ", ".join(missing)}
    if not shares:
        return {"id": id_, "label": label, "flag": False, "rule": rule, "detail": f"{span}: không năm nào lợi nhuận trước thuế dương"}
    top = max(shares, key=lambda y: shares[y])
    return {"id": id_, "label": label, "flag": False, "rule": rule,
            "detail": f"{span}: cao nhất năm {top}, {_pct(shares[top])} lợi nhuận trước thuế"}


def _afs_hidden_sign(statements: dict) -> dict:
    """Lãi FVTPL, lỗ nằm ở AFS (Behind the Numbers buổi 4, mục 9, cherry picking): FVTPL revaluation gains in profit while AFS revaluation
    loses in other comprehensive income, below the line, outside EPS, dividends and ESOP."""
    id_, label = "afs_hidden_loss", "Lãi FVTPL, lỗ nằm ở AFS"
    years, window, reason = _reval_years(statements)
    if reason:
        return {"id": id_, "label": label, "flag": None, "detail": reason}
    shares, nets, missing = {}, {}, []
    for y in window:
        pbt, afs = _year_line(years, y, "pbt"), _year_line(years, y, "afs_oci")
        gone = ([f"lợi nhuận trước thuế năm {y}"] if pbt is None else []) + ([f"đánh giá lại AFS năm {y}"] if afs is None else []) \
            + [f"{name} năm {y}" for line, name in REVAL_NEEDS if _year_line(years, y, line) is None]
        if gone:
            missing.extend(gone)
            continue
        net = fvtpl_reval_net(years[str(y)])
        if pbt > 0 and net > 0 and afs < 0:
            nets[y], shares[y] = net, -afs / pbt
    hits = [y for y, r in shares.items() if r >= AFS_SHARE]
    pct = _num(AFS_SHARE * 100, 0)
    rule = (f"{REVAL_YEARS} năm gần nhất: một năm lãi đánh giá lại FVTPL ròng dương mà đánh giá lại AFS lỗ từ {pct}% lợi nhuận trước thuế: "
            "mã lên nằm ở FVTPL để lãi vào lợi nhuận, mã xuống nằm ở AFS để lỗ ở dưới đường (thu nhập toàn diện khác), không vào EPS, cổ "
            "tức hay ESOP (cherry picking); đọc thuyết minh phân loại tài sản tài chính")
    span = f"{window[0]}–{window[-1]}"
    if hits:
        top = max(hits, key=lambda y: shares[y])
        detail = (f"Năm {top}: lãi đánh giá lại FVTPL ròng {_bn(nets[top])} vào lợi nhuận, lỗ đánh giá lại AFS "
                  f"{_bn(-_year_line(years, top, 'afs_oci'))} vào thu nhập toàn diện khác ({_pct(shares[top])} lợi nhuận trước thuế "
                  f"{_bn(_year_line(years, top, 'pbt'))})")
        others = [y for y in sorted(hits) if y != top]
        if others:
            detail += "; cũng bật: " + ", ".join(f"{y} ({_pct(shares[y])})" for y in others)
        return {"id": id_, "label": label, "flag": True, "rule": rule, "detail": detail}
    if missing:
        return {"id": id_, "label": label, "flag": None, "detail": "Thiếu " + ", ".join(missing)}
    return {"id": id_, "label": label, "flag": False, "rule": rule,
            "detail": f"{span}: không năm nào vừa lãi đánh giá lại FVTPL vừa lỗ AFS từ {pct}% lợi nhuận trước thuế"}


DRESS_DIP = Decimal("0.25")  # owner, 14/12/2026: Q4 borrowings at least a quarter under the lower of Q3 and the next Q1
DRESS_FLOOR = Decimal("0.05")  # borrowings at Q3 from 5% of Q3 total assets
DRESS_YEARS = 5
DRESS_LINES = (("st_debt", "vay ngắn hạn"), ("lt_debt", "vay dài hạn"), ("cash", "tiền"), ("total_assets", "tổng tài sản"))


def _dress_sign(record: dict) -> dict:
    """Số dư đẹp đúng ngày chốt năm (Behind the Numbers buổi 4: Lehman's Repo 105 paid debt down just before the books closed and borrowed
    again days after; JVC's cash parked over the closing date): borrowings at the fourth quarter's end far under both the third quarter and
    the next first quarter. Cash is shown, not counted: a high year-end cash balance can be the season's."""
    id_, label = "year_end_dressing", "Số dư đẹp đúng ngày chốt năm"
    quarters = record.get("quarters") or {}
    last = max((int(k[:4]) for k in quarters if k.endswith("-Q4") and f"{int(k[:4]) + 1}-Q1" in quarters), default=None)
    if last is None:
        return {"id": id_, "label": label, "flag": None, "detail": "Chưa năm nào có cả quý 4 và quý 1 năm sau"}
    window = range(last - DRESS_YEARS + 1, last + 1)
    dips, seen, missing = {}, {}, []
    considered = False
    for y in window:
        keys = (f"{y}-Q3", f"{y}-Q4", f"{y + 1}-Q1")
        gone = [f"{name} {_qname(k)}" for k in keys for line, name in DRESS_LINES
                if _q(quarters, k, line) is None and not (line == "total_assets" and k != keys[0])]
        if gone:
            missing.extend(gone)
            continue
        debt = [_q(quarters, k, "st_debt") + _q(quarters, k, "lt_debt") for k in keys]
        assets = _q(quarters, keys[0], "total_assets")
        if assets <= 0 or debt[0] < DRESS_FLOOR * assets:
            continue
        considered = True
        low = min(debt[0], debt[2])
        if low > 0:
            dips[y] = 1 - debt[1] / low
            seen[y] = (debt, [_q(quarters, k, "cash") for k in keys])
    hits = [y for y, d in dips.items() if d >= DRESS_DIP]
    rule = (f"{DRESS_YEARS} năm gần nhất: nợ vay quý 4 thấp hơn mức thấp hơn của quý 3 và quý 1 năm sau từ {_num(DRESS_DIP * 100, 0)}% (nợ vay quý 3 "
            f"từ {_num(DRESS_FLOOR * 100, 0)}% tổng tài sản): trả nợ ngay trước ngày chốt năm rồi vay lại (như Repo 105 của Lehman), hay nộp "
            "tiền vào tài khoản qua ngày chốt rồi rút ra (tiền mặt ảo); đọc thuyết minh vay và tiền, so với ngày đáo hạn các khoản vay. Tiền "
            "chỉ ghi để đối chiếu, không làm dấu hiệu bật: tiền cuối năm cao có thể do mùa vụ")
    span = f"{window[0]}–{window[-1]}"
    if hits:
        top = max(hits, key=lambda y: dips[y])
        debt, cash = seen[top]
        nxt = f"quý 1/{top + 1}"
        detail = (f"Năm {top}: nợ vay quý 3 {_bn(debt[0])}, quý 4 {_bn(debt[1])}, {nxt} {_bn(debt[2])}: quý 4 thấp hơn {_pct(dips[top])}; "
                  f"tiền quý 3 {_bn(cash[0])}, quý 4 {_bn(cash[1])}, {nxt} {_bn(cash[2])}")
        others = [y for y in sorted(hits) if y != top]
        if others:
            detail += "; cũng bật: " + ", ".join(f"{y} ({_pct(dips[y])})" for y in others)
        return {"id": id_, "label": label, "flag": True, "rule": rule, "detail": detail}
    if missing:
        return {"id": id_, "label": label, "flag": None, "detail": "Thiếu " + ", ".join(missing)}
    if not considered:
        return {"id": id_, "label": label, "flag": False, "rule": rule,
                "detail": f"{span}: không năm nào nợ vay quý 3 từ {_num(DRESS_FLOOR * 100, 0)}% tổng tài sản"}
    below = {y: d for y, d in dips.items() if d > 0}
    if not below:
        return {"id": id_, "label": label, "flag": False, "rule": rule,
                "detail": f"{span}: không năm nào nợ vay quý 4 thấp hơn cả quý 3 lẫn quý 1 năm sau"}
    top = max(below, key=lambda y: below[y])
    return {"id": id_, "label": label, "flag": False, "rule": rule,
            "detail": f"{span}: nợ vay quý 4 thấp nhất so với quý 3 và quý 1 năm sau ở năm {top}, {_pct(below[top])}"}


DUE_TIMES = Decimal("1.5")  # owner, 14/12/2026: borrowings due within 12 months from 1,5 times cash and short-term investments
DUE_FLOOR = Decimal("0.05")  # borrowings due from 5% of total assets
DUE_LINES = (("st_debt", "vay ngắn hạn"), ("cash", "tiền"), ("st_investments", "đầu tư ngắn hạn"), ("total_assets", "tổng tài sản"))


def _cash_ratio_note(cash: Decimal | None, cl: Decimal | None) -> str:
    """Thanh toán bằng tiền (bài Bộ chỉ số thanh khoản, owner 22/12/2026) beside a debt sign's own figures; no threshold, and nothing
    when the quarter lacks either line."""
    return "" if cash is None or cl is None or cl <= 0 else f"; thanh toán bằng tiền (tiền ÷ nợ ngắn hạn {_bn(cl)}) {_ratio(cash / cl)} lần"


def _due_sign(record: dict) -> dict:
    """Nợ vay đến hạn trong 12 tháng lớn (owner, 14/12/2026, after reading KDH's loan note): at the latest quarter, short-term borrowings,
    long-term debt due within 12 months included, against cash and short-term investments. Debt the balance sheet still holds as long-term
    is not counted, even when the note shows repayments starting within the year."""
    id_, label = "debt_due_large", "Nợ vay đến hạn trong 12 tháng lớn"
    quarters = record.get("quarters") or {}
    latest = max((k for k, row in quarters.items() if row.get("st_debt") not in (None, "")), default=None)
    if latest is None:
        return {"id": id_, "label": label, "flag": None, "detail": "Chưa có quý nào có vay ngắn hạn"}
    missing = [f"{name} {_qname(latest)}" for line, name in DUE_LINES if _q(quarters, latest, line) is None]
    if missing:
        return {"id": id_, "label": label, "flag": None, "detail": "Thiếu " + ", ".join(missing)}
    debt, cash, invest, assets = (_q(quarters, latest, line) for line, _ in DUE_LINES)
    rule = (f"quý gần nhất: vay và nợ thuê tài chính ngắn hạn (gồm vay dài hạn đến hạn trả trong 12 tháng) từ {_num(DUE_TIMES, 1)} lần tiền "
            f"và đầu tư tài chính ngắn hạn, khi khoản vay đó từ {_num(DUE_FLOOR * 100, 0)}% tổng tài sản: phải trả hay gia hạn nợ là động cơ "
            "làm đẹp số (giữ hạn mức, phát hành, đàm phán với ngân hàng); đọc thuyết minh vay xem ngày đáo hạn, bên cho vay và tài sản đảm bảo. "
            "Vay dài hạn chưa xếp vào đến hạn trả thì không tính, dù thuyết minh ghi bắt đầu trả gốc trong năm")
    where = _qname(latest)
    if assets <= 0 or debt < DUE_FLOOR * assets:
        return {"id": id_, "label": label, "flag": False, "rule": rule,
                "detail": f"{where}: vay ngắn hạn {_bn(debt)}, dưới {_num(DUE_FLOOR * 100, 0)}% tổng tài sản {_bn(assets)}"}
    liquid = cash + invest
    head = f"{where}: vay ngắn hạn (gồm vay dài hạn đến hạn trả) {_bn(debt)}, "
    tail = f"; bằng {_pct(debt / assets)} tổng tài sản {_bn(assets)}" + _cash_ratio_note(cash, _q(quarters, latest, "current_liabilities"))
    if liquid <= 0:
        return {"id": id_, "label": label, "flag": True, "rule": rule,
                "detail": head + f"không có tiền và đầu tư ngắn hạn (tiền {_bn(cash)}, đầu tư ngắn hạn {_bn(invest)})" + tail}
    times = debt / liquid
    return {"id": id_, "label": label, "flag": times >= DUE_TIMES, "rule": rule,
            "detail": head + f"gấp {_ratio(times)} lần tiền {_bn(cash)} và đầu tư ngắn hạn {_bn(invest)}" + tail + _loans_note(int(latest[:4]))}


# Cân đối tài sản – nguồn vốn (owner, 15/12/2026; CGBA buổi 4 phần IV mục 4): short-term liabilities above short-term assets in each of the
# last FUNDING_QUARTERS quarters, with short-term borrowing in each, is short-term money paying for long-term assets. A shortfall carried
# by customer advances and payables alone (no short-term borrowing) is the supplier's money, as Coteccons had: noted, not flagged.
FUNDING_QUARTERS = 4
FUNDING_LINES = (("current_assets", "tài sản ngắn hạn"), ("current_liabilities", "nợ ngắn hạn"), ("st_debt", "vay ngắn hạn"))


def _funding_sign(record: dict, sector: str | None) -> dict:
    """Vốn ngắn hạn tài trợ tài sản dài hạn: the balance-sheet rule that long-term assets want long-term money, at the last four quarters."""
    id_, label = "short_funds_long", "Vốn ngắn hạn tài trợ tài sản dài hạn"
    if sector in FINANCIAL:
        return {"id": id_, "label": label, "flag": None,
                "detail": "Không đánh giá: ngân hàng, chứng khoán, bảo hiểm không chia tài sản và nợ theo ngắn hạn, dài hạn như doanh nghiệp thường"}
    quarters = record.get("quarters") or {}
    latest = max((k for k, row in quarters.items() if row.get("current_assets") not in (None, "")), default=None)
    if latest is None:
        return {"id": id_, "label": label, "flag": None, "detail": "Chưa có quý nào có tài sản ngắn hạn"}
    keys = _quarters_back(latest, FUNDING_QUARTERS)
    for key in keys:
        for line, name in FUNDING_LINES:
            if _q(quarters, key, line) is None:
                return {"id": id_, "label": label, "flag": None, "detail": f"Thiếu {name} {_qname(key)}"}
    rows = [tuple(_q(quarters, key, line) for line, _ in FUNDING_LINES) for key in keys]
    short = [ca < cl for ca, cl, _ in rows]
    no_debt = [_qname(k) for k, (ca, cl, debt) in zip(keys, rows) if ca < cl and debt <= 0]
    ca, cl, debt = rows[-1]
    where = _qname(latest)
    cash = _q(quarters, latest, "cash")
    ratio = (f"hệ số thanh toán hiện hành {_ratio(ca / cl)} lần" + (f", thanh toán bằng tiền {_ratio(cash / cl)} lần" if cash is not None else "")
             if cl > 0 else "không có nợ ngắn hạn")
    if ca < cl:
        detail = (f"{where}: nợ ngắn hạn {_bn(cl)} vượt tài sản ngắn hạn {_bn(ca)} {_bn(cl - ca)} ({ratio}), vay ngắn hạn {_bn(debt)}; "
                  f"nợ ngắn hạn vượt tài sản ngắn hạn {sum(short)}/{FUNDING_QUARTERS} quý gần nhất")
    else:
        detail = (f"{where}: tài sản ngắn hạn {_bn(ca)}, nợ ngắn hạn {_bn(cl)} ({ratio})"
                  + (f"; nợ ngắn hạn vượt tài sản ngắn hạn {sum(short)}/{FUNDING_QUARTERS} quý gần nhất" if any(short) else ""))
    if no_debt:
        detail += (f"; {', '.join(no_debt)} không có vay ngắn hạn: phần thiếu đến từ chiếm dụng (người mua trả trước, phải trả), "
                   "không phải vay")
    return {"id": id_, "label": label, "flag": all(short) and not no_debt,
            "rule": f"nợ ngắn hạn lớn hơn tài sản ngắn hạn cả {FUNDING_QUARTERS} quý gần nhất và quý nào cũng có vay ngắn hạn: đang lấy vốn "
                    "ngắn hạn tài trợ tài sản dài hạn (nhà xưởng, dự án), nợ đến hạn mà tài sản chưa ra tiền là mất khả năng thanh toán "
                    "(CGBA buổi 4, nguyên tắc cân đối tài sản – nguồn vốn); phần thiếu chỉ do người mua trả trước, phải trả nhà cung cấp "
                    "thì không tính; đọc thuyết minh vay xem kỳ hạn và khả năng đảo nợ",
            "detail": detail}


# Mức cô đặc sở hữu (owner, 15/12/2026; CGBA buổi 2 mục 5.4): the two extremes of the lesson, stakes from 5% adding up to 80% or more
# (the controlling holder runs the listed company as its own) and officers holding under 5% together (little to gain from the profit they
# make for others: profit led out to their own firms, or ESOP after ESOP to raise their stake)
CONCENTRATED, OFFICERS_LOW = Decimal("0.80"), Decimal("0.05")
# Lãnh đạo nắm ít cổ phiếu is not judged (owner, 15/12/2026) where the largest holder has this much or the ticker is financial: officers
# there usually sit for the capital owner, so a small own stake says little
CONTROLLING = Decimal("0.50")


def _read_on(people: dict) -> str:
    at = people.get("fetched_at")
    return f"danh sách đọc ngày {_dmy(at[:10])}" if at else "chưa rõ ngày đọc danh sách"


def _dmy(iso: str) -> str:
    y, m, d = iso[:10].split("-")
    return f"{d}/{m}/{y}"


def _ownership_signs(people: dict, sector: str | None) -> list[dict]:
    c = concentration(people)
    on = _read_on(people)
    a = ("ownership_concentrated", "Sở hữu cô đặc quá cao")
    b = ("officers_low_stake", "Lãnh đạo nắm ít cổ phiếu")
    if c["largest"] is None:
        why = f"Chưa có tỷ lệ cổ đông lớn ({on})"
        return [{"id": a[0], "label": a[1], "flag": None, "detail": why}, {"id": b[0], "label": b[1], "flag": None, "detail": why}]
    major, largest, officers = Decimal(c["major"]), Decimal(c["largest"]), Decimal(c["officers"])
    oldest = f"; dòng công bố cũ nhất {_dmy(c['major_oldest'])}" if c["major_oldest"] else ""
    first = {"id": a[0], "label": a[1], "flag": major >= CONCENTRATED,
             "rule": f"các cổ đông từ 5% cộng lại từ {_num(CONCENTRATED * 100, 0)}%: cổ đông chi phối dễ coi công ty niêm yết như công ty riêng "
                     "(rút ruột, giao dịch với bên liên quan, đối xử bất bình đẳng với cổ đông nhỏ; CGBA buổi 2); VNDirect không có tỷ lệ Nhà nước "
                     "và tỷ lệ có thể đã đổi sau ngày công bố của từng dòng",
             "detail": f"{c['major_count']} cổ đông từ 5% nắm tổng {_pct(major)} (lớn nhất {_pct(largest)}){oldest}; {on}"}
    held = (f"{c['officers_count']} lãnh đạo đang nắm cổ phiếu, tổng {_pct(officers)}" if c["officers_count"]
            else "Nguồn không liệt kê lãnh đạo nào đang nắm cổ phiếu")
    rule = (f"lãnh đạo đang nắm cổ phiếu cộng lại dưới {_num(OFFICERS_LOW * 100, 0)}%: lợi nhuận làm ra phần lớn thuộc người khác nên dễ "
            "nảy động cơ tuồn lợi nhuận ra công ty riêng hoặc phát hành ESOP liên tục để tăng tỷ lệ (CGBA buổi 2); không đánh giá khi cổ đông "
            f"lớn nhất nắm từ {_num(CONTROLLING * 100, 0)}% hoặc mã thuộc ngân hàng, chứng khoán, bảo hiểm vì lãnh đạo ở đó thường là người đại "
            "diện vốn; nguồn chỉ liệt kê người đang nắm cổ phiếu, không gồm người có liên quan")
    if largest >= CONTROLLING:
        skip = f"cổ đông lớn nhất nắm {_pct(largest)}"
    elif sector in FINANCIAL:
        skip = f"ngành {sector.lower()} có"
    else:
        skip = None
    if skip:
        second = {"id": b[0], "label": b[1], "flag": None, "rule": rule,
                  "detail": f"Không đánh giá: {skip}{' nên' if largest >= CONTROLLING else ''} lãnh đạo thường là người đại diện vốn; {held[0].lower() + held[1:]}; {on}"}
    else:
        second = {"id": b[0], "label": b[1], "flag": officers < OFFICERS_LOW, "rule": rule,
                  "detail": f"{held}; cổ đông lớn nhất {_pct(largest)}; {on}"}
    return [first, second]


# Đổi lãnh đạo (owner, 15/12/2026; CGBA buổi 3 mục 2.2): around a new or departing chair or CEO (market/personnel_news.py), the parent's
# profit of the quarter before the news' quarter up this much on a year before is báo công (the outgoing team dressing its record); the
# news' quarter or the next with a loss, the profit down this much, or a bank's provisions up this much is tắm lớn (the newcomer clearing
# the books in its first reports)
BOAST_UP, BATH_DOWN, BATH_PROVISION = Decimal("0.5"), Decimal("-0.5"), Decimal("0.5")


def _quarter_of(day: str) -> tuple[int, int]:
    return int(day[:4]), (int(day[5:7]) - 1) // 3 + 1


def _shift(y: int, q: int, n: int) -> tuple[int, int]:
    i = y * 4 + q - 1 + n
    return i // 4, i % 4 + 1


def _qv(quarters: dict, key: str, y: int, q: int) -> Decimal | None:
    v = (quarters.get(f"{y}-Q{q}") or {}).get(key)
    try:
        return None if v in (None, "") else Decimal(str(v))
    except ArithmeticError:
        return None


def _yoy(quarters: dict, key: str, y: int, q: int) -> Decimal | None:
    now, then = _qv(quarters, key, y, q), _qv(quarters, key, y - 1, q)
    return None if now is None or then is None or then <= 0 else now / then - 1


def _signed(x: Decimal) -> str:
    return ("+" if x > 0 else "") + _pct(x)


def _around_change(quarters: dict, day: str) -> tuple[list[str], bool, bool]:
    """The words for the quarter before the news' quarter and the two from it, whether báo công or tắm lớn shows, and whether any figure was read."""
    y, q = _quarter_of(day)
    parts, hit, read = [], False, False
    by, bq = _shift(y, q, -1)
    g = _yoy(quarters, "npat_parent", by, bq)
    if g is None:
        parts.append(f"Q{bq}/{by} chưa có số")
    else:
        read = True
        hit |= (boast := g >= BOAST_UP)
        parts.append(f"Q{bq}/{by} LNST công ty mẹ {_signed(g)} so cùng kỳ" + (" (báo công)" if boast else ""))
    for n in (0, 1):
        ay, aq = _shift(y, q, n)
        profit = _qv(quarters, "npat_parent", ay, aq)
        if profit is None:
            parts.append(f"Q{aq}/{ay} chưa có số")
            continue
        read = True
        if profit < 0:
            hit = True
            parts.append(f"Q{aq}/{ay} lỗ (tắm lớn)")
            continue
        words, bath = [], False
        if (g := _yoy(quarters, "npat_parent", ay, aq)) is not None:
            words.append(f"LNST công ty mẹ {_signed(g)} so cùng kỳ")
            bath |= g <= BATH_DOWN
        if (p := _yoy(quarters, "provision_expense", ay, aq)) is not None:
            words.append(f"dự phòng {_signed(p)} so cùng kỳ")
            bath |= p >= BATH_PROVISION
        hit |= bath
        parts.append(f"Q{aq}/{ay} " + (", ".join(words) if words else "chưa có số cùng kỳ") + (" (tắm lớn)" if bath else ""))
    return parts, hit, read


def _leadership_sign(news: dict, quarters: dict) -> dict:
    id_, label = "leadership_change", "Đổi lãnh đạo: báo công, tắm lớn"
    rule = (f"tin VNDirect bổ nhiệm mới hay miễn nhiệm Chủ tịch HĐQT, Tổng Giám đốc (không tính phó, tái bổ nhiệm); báo công khi LNST công ty "
            f"mẹ quý ngay trước quý có tin tăng từ {_num(BOAST_UP * 100, 0)}% so cùng kỳ, tắm lớn khi quý có tin hoặc quý sau lỗ, LNST giảm từ "
            f"{_num(-BATH_DOWN * 100, 0)}% hay dự phòng (ngân hàng) tăng từ {_num(BATH_PROVISION * 100, 0)}% (CGBA buổi 3: ban cũ đẩy lãi "
            "trước chuyển giao, ban mới trích lập tối đa ở kỳ đầu như VietinBank 2018; Vietcombank trích lập trước nên không sốc khi đổi người); "
            "tiêu đề không cho biết người cũ hay mới, đọc tin để chắc")
    since = news.get("tu_ngay")
    tail = f"Tin nhân sự VNDirect đã lưu từ {_dmy(since)}" if since else "Chưa rõ tin nhân sự lưu từ ngày nào"
    items = sorted(news.get("tin") or [], key=lambda i: i.get("ngay") or "")
    if not items:
        start = f" từ {_dmy(since)}" if since else ""
        return {"id": id_, "label": label, "flag": False, "rule": rule,
                "detail": f"Không có tin đổi Chủ tịch HĐQT hay Tổng Giám đốc{start} (tin nhân sự VNDirect)"}
    lines, hit, read = [], False, False
    for i in items:
        parts, h, r = _around_change(quarters, i["ngay"][:10])
        hit, read = hit or h, read or r
        lines.append(f"{_dmy(i['ngay'][:10])} {i['tieu_de']}: " + "; ".join(parts))
    return {"id": id_, "label": label, "flag": True if hit else False if read else None, "rule": rule,
            "detail": ". ".join(lines) + f". {tail}"}


# Bán ra quanh đợt ESOP (owner, 15/12/2026; CGBA buổi 2 mục 5.3): an insider's own sale or registered sale within this many days either
# side of an ESOP issue; issues looked at over the three years before the notices were read
ESOP_WINDOW, ESOP_YEARS = timedelta(days=90), 3
SELLS = {"Bán": "bán", "Đăng kí bán": "đăng kí bán"}
INSIDER_OWN = re.compile(r"(?<!liên quan )của người nội bộ\s+", re.I)  # "Người nội bộ" too; "liên quan của Người nội bộ" is a related person


def _esop_days(book: list[dict], news: list[dict]) -> dict[date, str]:
    days: dict[date, str] = {}
    for e in book:
        if e.get("date"):
            days.setdefault(date.fromisoformat(e["date"][:10]), "Sổ ESOP")
    for i in news:
        if i.get("kind") == "ket_qua" and i.get("ngay"):
            days.setdefault(date.fromisoformat(i["ngay"][:10]), "báo cáo kết quả phát hành")
    return days


def _shares_vn(n) -> str:
    return f"{int(n):,}".replace(",", ".")


def _esop_rebalance_sign(insider: dict, book: list[dict], news: list[dict]) -> dict:
    """Insiders selling their own free shares around an ESOP issue (the lesson's "tái cân bằng": the restricted ESOP shares come in, as
    many free ones go out at the market price, the year's lock-up then means nothing). Only notices titled as an insider's own; an issue
    whose window starts before the oldest notice kept cannot be read."""
    id_, label = "esop_rebalance", "Bán ra quanh đợt ESOP"
    deals = insider.get("deals") or []
    oldest = min((date.fromisoformat(d["date"]) for d in deals), default=None)
    read_on = date.fromisoformat(str(insider.get("fetched_at") or date.today().isoformat())[:10])
    since = read_on.replace(year=read_on.year - ESOP_YEARS)
    days = {d: why for d, why in _esop_days(book, news).items() if d >= since}
    kept = f"Tin giao dịch nội bộ đã lưu từ {_dmy(oldest.isoformat())}" if oldest else "Chưa lưu tin giao dịch nội bộ nào"
    rule = (f"người nội bộ tự bán hoặc đăng ký bán cổ phiếu trong {ESOP_WINDOW.days // 30} tháng trước, sau một đợt ESOP (ngày trong Sổ ESOP hoặc "
            "ngày báo cáo kết quả phát hành): nhận cổ phiếu ESOP giá rẻ bị hạn chế chuyển nhượng rồi bán ra số cổ phiếu tự do tương ứng, tổng nắm "
            "giữ không đổi mà đã chốt tiền (tái cân bằng, CGBA buổi 2); chỉ tính tin của chính người nội bộ, không gồm người, tổ chức có liên "
            "quan; nguồn không nói ai nhận ESOP")
    if not days:
        return {"id": id_, "label": label, "flag": False, "rule": rule,
                "detail": f"Không thấy đợt ESOP nào trong {ESOP_YEARS} năm (Sổ ESOP, báo cáo kết quả phát hành). {kept}"}
    parts, hit, read = [], False, 0
    for d in sorted(days, reverse=True):
        head = f"Đợt ESOP {_dmy(d.isoformat())} ({days[d]})"
        if oldest is None or d - ESOP_WINDOW < oldest:
            parts.append(f"{head}: chưa lưu tin giao dịch nội bộ đủ xa để xem")
            continue
        read += 1
        sells = sorted((x for x in deals if x.get("kind") in SELLS and INSIDER_OWN.search(x.get("title", ""))
                        and abs(date.fromisoformat(x["date"]) - d) <= ESOP_WINDOW), key=lambda x: x["date"])
        if not sells:
            unread = sum(1 for x in deals if x.get("kind") is None and not x.get("khong_giao_dich") and x.get("title", "").startswith("Báo cáo")
                         and INSIDER_OWN.search(x["title"]) and abs(date.fromisoformat(x["date"]) - d) <= ESOP_WINDOW)
            parts.append(f"{head}: không có tin người nội bộ bán trong {ESOP_WINDOW.days // 30} tháng trước, sau"
                         + (f" ({unread} báo cáo của người nội bộ không ghi loại hoặc khối lượng)" if unread else ""))
            continue
        hit = True
        parts.append(f"{head}: người nội bộ bán trong {ESOP_WINDOW.days // 30} tháng trước, sau: " + "; ".join(
            f"{_dmy(x['date'])} {INSIDER_OWN.split(x['title'])[-1].strip()} {SELLS[x['kind']]}"
            + (f" {_shares_vn(x['shares'])} cổ phiếu" if x.get("shares") else "") for x in sells))
    flag = True if hit else (False if read else None)
    return {"id": id_, "label": label, "flag": flag, "rule": rule, "detail": "; ".join(parts) + f". {kept}"}


ALTMAN_CUT = Decimal("1.1")  # owner, 15/12/2026: Altman 4 biến under 1,1, the lesson's distress zone (CGBA tệp 2.3c)
Z_LINES = (("current_assets", "tài sản ngắn hạn"), ("total_assets", "tổng tài sản"), ("current_liabilities", "nợ ngắn hạn"),
           ("liabilities", "nợ phải trả"), ("retained", "LNST chưa phân phối"), ("revenue", "doanh thu thuần"),
           ("pbt", "lợi nhuận trước thuế"), ("interest", "chi phí lãi vay"))
Z_NAMES = (("z_altman5", "Altman 5 biến"), ("z_taffler", "Taffler"))


def _z_of(record: dict, y: str) -> dict[str, Decimal | None]:
    row = (record.get("years") or {}).get(y) or {}
    close = ((record.get("year_end_close") or {}).get(y) or {}).get("close")
    flows = {k: Decimal(str(row[k])) if row.get(k) not in (None, "") else None for k in ("revenue", "pbt", "interest")}
    return z_scores(row, flows, cap_at(row, Decimal(str(close)) if close else None))


def _altman_sign(record: dict) -> dict:
    """Điểm Z (owner, 15/12/2026; CGBA tệp 2.3c): Altman 4 biến of the latest year with a balance sheet, market value at the year's last
    close as in the lesson, flagged under 1,1; the detail gives its four terms, the lesson's other two models and the years before."""
    id_, label = "altman_z", "Điểm Z (Altman) vùng nguy hiểm"
    years = record.get("years") or {}
    latest = max((y for y, row in years.items() if row.get("total_assets") not in (None, "")), default=None)
    if latest is None:
        return {"id": id_, "label": label, "flag": None, "detail": "Chưa có năm nào có bảng cân đối kế toán"}
    row = years[latest]
    missing = [name for line, name in Z_LINES if row.get(line) in (None, "")]
    if not ((record.get("year_end_close") or {}).get(latest) or {}).get("close"):
        missing.append("giá đóng cửa cuối năm")
    if missing:
        return {"id": id_, "label": label, "flag": None, "detail": f"Năm {latest}: thiếu {', '.join(missing)}, không tính được điểm Altman"}
    z = _z_of(record, latest)
    if z["z_altman4"] is None:
        return {"id": id_, "label": label, "flag": None,
                "detail": f"Năm {latest}: tổng tài sản, nợ phải trả hoặc nợ ngắn hạn không dương, không tính được điểm Altman"}
    g = {k: Decimal(str(row[k])) for k, _ in Z_LINES}
    terms = altman4_terms(g, g["pbt"] + g["interest"], cap_at(row, Decimal(str(record["year_end_close"][latest]["close"]))))
    score = z["z_altman4"]
    others = "; ".join(f"{name} {_num(z[k], 2)} ({z_zone(k, z[k])})" for k, name in Z_NAMES if z[k] is not None)
    before = [f"{y}: {_num(s, 2)}" for y in (str(int(latest) - 2), str(int(latest) - 1)) if (s := _z_of(record, y)["z_altman4"]) is not None]
    detail = (f"Năm {latest}: Altman 4 biến {_num(score, 2)} ({z_zone('z_altman4', score)}): "
              + " · ".join(f"{name} {_num(t, 2)}" for name, t in zip(("vốn lưu động", "LNST chưa phân phối", "EBIT", "vốn hoá so với nợ"), terms))
              + (f"; {others}" if others else "") + (f"; năm trước: {' · '.join(before)}" if before else ""))
    return {"id": id_, "label": label, "flag": score < ALTMAN_CUT, "value": format(score.quantize(Decimal("0.01"), ROUND_HALF_UP), "f"),
            "rule": f"Altman 4 biến (bài CGBA 2.3c, vốn hoá theo giá đóng cửa cuối năm) dưới {_num(ALTMAN_CUT, 1)}, vùng nguy hiểm của bài: "
                    "công ty gần vùng phá sản có động cơ làm đẹp số (giữ hạn mức vay, tránh vi phạm cam kết nợ, phát hành); đọc thuyết minh vay, "
                    "tài sản đảm bảo và đoạn hoạt động liên tục của kiểm toán. Hệ số ước lượng trên doanh nghiệp nước ngoài và LNST chưa phân phối "
                    "ở Việt Nam thấp hơn lợi nhuận giữ lại của mô hình: chỉ là dấu hiệu cần đọc kỹ, không kết luận",
            "detail": detail}


def _q4_signs(quarters: dict | None, sector: str | None) -> list[dict]:
    if quarters is None or sector in FINANCIAL:
        return []
    q = quarters.get("quarters") or {}
    return [_q4_revenue_sign(q), _q4_rescue_sign(q), _quarter_spike_sign(q), _progress_sign(quarters), _divest_sign(quarters),
            _other_income_sign(quarters), _bath_sign(quarters), _unpaid_sign(quarters), _capitalised_sign(quarters),
            _dress_sign(quarters), _due_sign(quarters), _altman_sign(quarters)]


def _loss_sign(a: dict[int, dict[str, Decimal]], y: int, matched: set[int] = frozenset()) -> dict:
    """Lỗ nhiều năm liền (owner, 13/12/2026; YEG in the lesson, two losing years before the one it had to show a profit): the years in a row
    up to the latest with a loss."""
    label = "Lỗ nhiều năm liền"
    if "profit" not in a.get(y - 1, {}):
        return {"id": "loss_streak", "label": label, "flag": None, "detail": "Cần lợi nhuận của 2 năm gần nhất"}
    streak = []
    for k in range(y, y - 10, -1):
        if "profit" not in a.get(k, {}) or a[k]["profit"] >= 0:
            break
        streak.append(k)
    if len(streak) < 2:
        return {"id": "loss_streak", "label": label, "flag": False,
                "detail": f"Năm {y}: {_gain(a[y]['profit'])}; năm {y - 1}: {_gain(a[y - 1]['profit'])}"}
    return {"id": "loss_streak", "label": label, "flag": True,
            "rule": "lợi nhuận sau thuế âm từ 2 năm liền đến năm gần nhất: năm sau có động cơ báo lãi bằng mọi giá, vì lỗ 3 năm liên tục là trường "
                    "hợp hủy niêm yết bắt buộc (điểm e khoản 1 Điều 120 Nghị định 155/2020/NĐ-CP, sửa đổi bởi Nghị định 245/2025/NĐ-CP: lỗ trên "
                    "BCTC năm đã kiểm toán 3 năm liên tục gần nhất)",
            "detail": f"Lỗ {len(streak)} năm liền đến năm {y}: " + ", ".join(f"{k}: {_gain(a[k]['profit'])}" for k in sorted(streak))
                      + (_delisting_loss(sorted(streak), y, matched) if len(streak) >= 3 else "")}


def _delisting_loss(streak: list[int], y: int, matched: set[int]) -> str:
    """Point e: the "if on the audited statements" falls away when every losing year matched them (Lợi nhuận đối chiếu BCTC, 13/12/2026)."""
    point = "(điểm e khoản 1 Điều 120 Nghị định 155/2020/NĐ-CP, sửa đổi bởi Nghị định 245/2025/NĐ-CP)"
    if set(streak) <= matched:
        return (f". Trường hợp hủy niêm yết bắt buộc nếu năm {y} là năm gần nhất; lỗ của các năm {', '.join(map(str, streak))} khớp BCTC năm đã "
                f"kiểm toán {point}")
    return f". Trường hợp hủy niêm yết bắt buộc nếu đúng trên BCTC năm đã kiểm toán và năm {y} là năm gần nhất {point}"


ESOP_SHARE = Decimal("0.10")  # owner, 13/12/2026
ESOP_YEARS = 3


def _esop_sign(entries: list[dict], a: dict[int, dict[str, Decimal]], hints: list[dict] = ()) -> dict | None:
    """Chi phí ESOP lớn so với lợi nhuận (owner, 13/12/2026; Sổ ESOP nhập tay, domain/esop): the issues the owner entered for the latest
    three years, each year's cost (shares times the market price less the issue price) against its profit after tax. hints: years
    with an ESOP result report on VNDirect but no issue in the book (market/esop_news.esop_hints): they leave the sign unevaluated. A
    year with only a resolution or notice (loai "chua_ket_qua", 14/12/2026) is a reminder in the book, not here: the issue may not have
    happened."""
    from investment_agent.domain.esop import yearly
    hints = [h for h in hints if h.get("loai", "ket_qua") == "ket_qua"]
    label = "Chi phí ESOP lớn so với lợi nhuận"
    years = [y for y, row in a.items() if "profit" in row]
    y = max(years) if years else max([int(e["year"]) for e in entries] + [int(h["nam"]) for h in hints])
    rows = [r for r in yearly(entries, {str(k): row["profit"] for k, row in a.items() if "profit" in row}) if y - ESOP_YEARS < int(r["year"]) <= y]
    unbooked = sorted(h["nam"] for h in hints if y - ESOP_YEARS < int(h["nam"]) <= y)
    if not entries and not unbooked:
        return None
    if not rows and not unbooked:
        latest = max(e["year"] for e in entries)
        return {"id": "esop_cost", "label": label, "flag": False,
                "detail": f"Không có đợt ESOP nhập tay trong {y - ESOP_YEARS + 1}–{y} (đợt gần nhất năm {latest})"}

    def text(r: dict) -> str:
        if r["cost"] is None:
            return f"{r['year']}: {r['missing']}"
        if r["profit"] is None:
            return f"{r['year']}: chi phí ESOP {_bn(Decimal(r['cost']))}, {r['missing'][0].lower() + r['missing'][1:]}"
        cost, profit = Decimal(r["cost"]), Decimal(r["profit"])
        share = f" = {_pct(Decimal(r['share']))}" if r["share"] is not None else ""
        return f"{r['year']}: chi phí ESOP {_bn(cost)}{share} LNST {_bn(profit)}, còn {_bn(profit - cost)} nếu ghi vào chi phí"

    flagged = any((r["share"] is not None and Decimal(r["share"]) >= ESOP_SHARE)
                  or (r["cost"] is not None and r["profit"] is not None and Decimal(r["profit"]) <= 0 < Decimal(r["cost"])) for r in rows)
    flag = True if flagged else None if unbooked or any(r["cost"] is None or r["profit"] is None for r in rows) else False
    parts = [text(r) for r in rows] + [f"{n}: có tin kết quả phát hành ESOP trên VNDirect nhưng Sổ ESOP chưa có đợt nào của năm này" for n in unbooked]
    return {"id": "esop_cost", "label": label, "flag": flag, "detail": " · ".join(parts),
            "rule": f"chi phí ESOP (số cổ phiếu × (thị giá ngày phát hành − giá phát hành)) của năm từ {_pct(ESOP_SHARE, 0)} LNST năm đó, hoặc LNST "
                    "không dương: VAS không ghi khoản này vào chi phí, IFRS 2 thì có, nên lợi nhuận báo cáo cao hơn bản chất"}


# Quy trình điều tra 5 bước (owner, 13/12/2026; Behind the Numbers buổi 2, Long Phan): each sign under the step it serves.
STEPS = [(1, "Động cơ", "Ban điều hành có lý do để thổi lãi hay dìm lãi không: lỗ kéo dài, ý kiến kiểm toán, sắp phát hành, nợ đến hạn?",
          ("loss_streak", "accumulated_loss", "audit_opinion", "review_opinion", "audited_profit", "dilution_risk", "preferred_equity", "issue_cash_outflow", "outside_funding", "supplier_stretch",
           "low_interest_cover", "interest_cover_weak", "interest_unpaid", "debt_due_large", "short_funds_long", "liquidity_falling", "leverage_rising", "net_debt_ebitda_high", "dividends_over_profit", "borrowed_dividends", "debt_funded_capex", "altman_z", "ownership_concentrated", "officers_low_stake", "esop_rebalance", "esop_cost",
           "leadership_change", "restated_comparatives", "consolidation_scope", "published_revised")),
         (2, "Khoanh vùng", "Nghi thổi lãi thì soi bên tài sản (bước 3–4); nghi dìm lãi thì soi nợ phải trả, dự phòng và nợ tiềm tàng.",
          ("legal_matters", "supply_chain_debt", "contingent_outpace_loans", "big_bath", "cookie_jar")),
         (3, "Dồn tích", "Lợi nhuận có tiền về không, hay chỉ nằm ở phải thu và ước tính?",
          ("profit_without_cash", "accruals", "paper_income", "financial_profit", "receivables_outpace_revenue", "inventory_piling", "revenue_jump_costs", "q4_revenue",
           "q4_rescue", "quarter_spike", "divest_gain_no_cash", "one_off_investment_gain", "other_income_large", "fvtpl_reval_profit", "afs_hidden_loss",
           "progress_receivable", "gross_margin_swing", "low_tax_rate", "minority_profit", "minority_profit_shift", "deferred_tax_profit", "m_score", "dechow_f")),
         (4, "Biến đổi tài sản", "Phải thu có bị chuyển thành khoản khác: phải thu khác, trả trước, chi phí trả trước, lợi thế thương mại, dở dang?",
          ("other_receivables", "prepay_suppliers", "accrual_shift", "prepaid_outpace_revenue", "goodwill_large", "cip_growth", "cip_transfer", "long_assets_outpace_revenue", "interest_capitalised", "cash_on_hand", "year_end_dressing",
           "idle_cash", "equity_outside_profit")),
         (5, "Chất lượng lợi nhuận", "Tổng hợp bốn bước trên cùng F-Score; chỉ là điểm cần đọc kỹ báo cáo, không kết luận và không phải lời khuyên mua bán.",
          ())]
STEP_OF = {i: n for n, _, _, ids in STEPS for i in ids}


def forensic_steps(signs: list[dict]) -> list[dict]:
    """The five steps, each with the ids of its signs in the order given, how many are on and how many could be read; step 5 adds them up."""
    out = []
    for n, title, question, _ in STEPS:
        mine = [s for s in signs if STEP_OF.get(s["id"], 4) == n] if n < 5 else []
        out.append({"step": n, "title": title, "question": question, "ids": [s["id"] for s in mine],
                    "flagged": sum(1 for s in mine if s["flag"]), "evaluated": sum(1 for s in mine if s["flag"] is not None)})
    out[4]["flagged"], out[4]["evaluated"] = sum(s["flagged"] for s in out[:4]), sum(s["evaluated"] for s in out[:4])
    return out


AUDIT_KINDS = {"chap_nhan": "chấp nhận toàn phần", "ngoai_tru": "ngoại trừ", "trai_nguoc": "trái ngược", "tu_choi": "từ chối đưa ra ý kiến"}
AUDIT_MODIFIED = {"ngoai_tru", "trai_nguoc", "tu_choi"}


def _audit_year(y: dict, kinds: dict = AUDIT_KINDS, prefix: str = "") -> str:
    if y.get("kind") is None:
        return f"{prefix}{y['nam']}: {y.get('missing') or 'không nhận ra loại ý kiến'}"
    text = f"{prefix}{y['nam']}: {kinds[y['kind']]}"
    if y.get("emphasis"):
        text += ", có vấn đề cần nhấn mạnh" + (" (nghi ngờ khả năng hoạt động liên tục)" if y.get("going_concern") else "")
    return text + (f" (trang {_pages(y['pages'])})" if y.get("pages") else "")


def _audit_sign(audit: dict) -> dict:
    """Ý kiến kiểm toán (owner, 13/12/2026; market/audit_opinions): the auditor's opinion on the latest audited annual statements read,
    with the years before and the qualified years in a row."""
    label = "Ý kiến kiểm toán không phải chấp nhận toàn phần"
    years = audit.get("years") or []
    if not years:
        return {"id": "audit_opinion", "label": label, "flag": None,
                "detail": "Chưa đọc báo cáo năm đã kiểm toán (lượt 20:00 đọc dần từ CafeF, tối đa 30 báo cáo một đêm)"}
    latest = years[0]
    detail = "; ".join(("Năm " if i == 0 else "năm ") + _audit_year(y) for i, y in enumerate(years))
    streak = audit.get("qualified_streak") or 0
    point = "(điểm h khoản 1 Điều 120 Nghị định 155/2020/NĐ-CP)"  # signed text read 13/12/2026
    if latest.get("kind") == "ngoai_tru" and streak:
        detail += f". Ngoại trừ {streak} năm liền đến năm {latest['nam']}"
        if streak >= 3:
            detail += f": trường hợp hủy niêm yết bắt buộc nếu năm {latest['nam']} là BCTC năm gần nhất {point}"
    if latest.get("kind") in ("trai_nguoc", "tu_choi"):
        detail += (f". Ý kiến kiểm toán BCTC năm {latest['nam']} là {AUDIT_KINDS[latest['kind']]}: trường hợp hủy niêm yết bắt buộc nếu đây là BCTC "
                   f"năm gần nhất {point}")
    if latest.get("kind") in AUDIT_MODIFIED and latest.get("quote"):
        detail += f". Đoạn ý kiến năm {latest['nam']}: “{latest['quote']}”"
    return {"id": "audit_opinion", "label": label, "flag": None if latest.get("kind") is None else latest["kind"] in AUDIT_MODIFIED,
            "rule": "ý kiến kiểm toán BCTC năm gần nhất đã đọc là ngoại trừ, trái ngược hoặc từ chối đưa ra ý kiến (đọc trang báo cáo kiểm toán "
                    "trong 20 trang đầu BCTC năm trên CafeF); ngoại trừ 3 năm liên tiếp là trường hợp hủy niêm yết bắt buộc theo điểm h khoản 1 "
                    "Điều 120 Nghị định 155/2020/NĐ-CP; trái ngược hoặc từ chối cho ý kiến với BCTC năm gần nhất, hoặc tổ chức kiểm toán "
                    "không chấp nhận kiểm toán, cũng là trường hợp hủy niêm yết bắt buộc theo cùng điểm (đọc bản ký số Nghị định "
                    "155/2020/NĐ-CP; Nghị định 245/2025/NĐ-CP không sửa điểm này)",
            "detail": detail}


REVIEW_KINDS = {**AUDIT_KINDS, "tu_choi": "từ chối đưa ra kết luận"}
UNIT_NAMES = {1: "đồng", 1000: "nghìn đồng", 1_000_000: "triệu đồng"}


def _dots(x: Decimal) -> str:
    return f"{x:,}".replace(",", ".")


def _fiscal_profit(quarters: dict | None, end: dict) -> tuple[Decimal | None, str]:
    """VNDirect's profit after tax over the four quarters of a year ending on `end` (a quarter's end), or why not."""
    if end["thang"] % 3 or end["ngay"] < 28:
        return None, "năm tài chính không kết thúc cuối quý"
    y, k = end["nam"], end["thang"] // 3
    keys = [(y - 1, j) for j in range(k + 1, 5)] + [(y, j) for j in range(1, k + 1)]
    figures = ((quarters or {}).get("quarters") or {})
    missing = [f"Q{j}/{yy}" for yy, j in keys if (figures.get(f"{yy}-Q{j}") or {}).get("npat") is None]
    if missing:
        return None, f"VNDirect thiếu quý {', '.join(missing)}"
    first, last = keys[0], keys[-1]
    return sum(Decimal(figures[f"{yy}-Q{j}"]["npat"]) for yy, j in keys), f"Q{first[1]}/{first[0]}–Q{last[1]}/{last[0]}"


def _profit_checks(audit: dict | None, a: dict[int, dict[str, Decimal]], quarters: dict | None = None) -> list[tuple[str, str | None, str]]:
    """(year, "match" / "mismatch" / None, what was read) for every audited year read with its income statement pages kept: VNDirect's
    profit after tax against the audited line, exactly, in the unit the page states; a page stating none matches only digit for digit
    in đồng, thousands or millions. Nothing is rounded but VNDirect's figure to the page's unit. A report whose own year ends elsewhere
    than 31/12 (Lợi nhuận đối chiếu theo năm tài chính, owner 23/12/2026) is set against the four quarters of that year in `quarters`
    (the stored VNDirect statements), named by its end; one of a company whose year ends so with its own end unread is not compared."""
    out = []
    fiscal = (audit or {}).get("fiscal_year_end")
    odd_company = bool(fiscal) and (fiscal["ngay"], fiscal["thang"]) != (31, 12)
    for row in (audit or {}).get("years") or []:
        found = row.get("loi_nhuan")
        if found is None:
            continue
        end, via = row.get("ket_thuc"), ""
        named = f"tài chính kết thúc {end['ngay']:02d}/{end['thang']:02d}/{end['nam']}" if end and (end["ngay"], end["thang"]) != (31, 12) else row["nam"]
        from investment_agent.market.filings import is_parent_only
        if is_parent_only(row.get("tieu_de") or ""):  # the parent's own statements against the group's (SBT 2024/25, owner 23/12/2026)
            out.append((named, None, "không đối chiếu được, BCTC đã lưu là bản công ty mẹ (CafeF chưa có bản hợp nhất năm này), còn VNDirect là "
                                     "số hợp nhất"))
            continue
        if end and (end["ngay"], end["thang"]) != (31, 12):
            nam = f"tài chính kết thúc {end['ngay']:02d}/{end['thang']:02d}/{end['nam']}"  # not a calendar year: never in `matched`
            vnd, via = _fiscal_profit(quarters, end)
            if vnd is None and found["value"] is not None:
                out.append((nam, None, f"không đối chiếu được, {via}"))
                continue
            via = f"; VNDirect cộng 4 quý {via}"
        elif end is None and odd_company:
            out.append((row["nam"], None, "không đối chiếu được, không đọc được ngày kết thúc năm trên trang báo cáo"))
            continue
        else:
            nam, vnd = row["nam"], a.get(int(row["nam"]), {}).get("profit")
        if found["value"] is None:
            out.append((nam, None, found["missing"]))
            continue
        if vnd is None:
            out.append((nam, None, "VNDirect chưa có lợi nhuận năm này"))
            continue
        value, unit, page = found["value"], found["unit"], found["page"]
        if unit is None:
            fit = next((u for u in UNIT_NAMES if value * u == vnd), None)
            out.append((nam, "match", f"khớp, {_gain(vnd)} (trang {page}, trang không ghi đơn vị: khớp khi tính theo {UNIT_NAMES[fit]}{via})")
                       if fit else (nam, None, f"không đối chiếu được, trang không ghi đơn vị (BCTC {_dots(value)}, VNDirect {_dots(vnd)} đồng)"))
        elif (vnd / unit).quantize(Decimal(1), ROUND_HALF_UP) == value:
            out.append((nam, "match", f"khớp, {_gain(vnd)} (trang {page}{via})"))
        else:
            out.append((nam, "mismatch", f"lệch, VNDirect {_dots(vnd)} đồng, BCTC {_dots(value)} {UNIT_NAMES.get(unit, 'đồng')} (trang {page}, "
                                         f"dòng “{found['line']}”{via})"))
    return out


def _audited_profit_sign(checks: list[tuple[str, str | None, str]]) -> dict:
    """Lợi nhuận VNDirect lệch BCTC năm đã kiểm toán (owner, 13/12/2026): on when a year read differs, off when every year compared matched."""
    label = "Lợi nhuận VNDirect lệch BCTC năm đã kiểm toán"
    if not checks:
        return {"id": "audited_profit", "label": label, "flag": None,
                "detail": "Chưa đọc trang báo cáo kết quả kinh doanh của BCTC năm đã kiểm toán (lượt 20:00 đọc lại dần, tối đa 30 báo cáo một đêm)"}
    results = {r for _, r, _ in checks}
    return {"id": "audited_profit", "label": label,
            "flag": True if "mismatch" in results else False if "match" in results else None,
            "rule": "lợi nhuận sau thuế năm của VNDirect (dòng 23003) khác dòng lợi nhuận sau thuế (mã số 60; ngân hàng không có mã) trên báo cáo "
                    "kết quả kinh doanh của BCTC năm đã kiểm toán (20 trang đầu, bản hợp nhất nếu CafeF có), so đúng từng số theo đơn vị trang "
                    "ghi; lệch thì các dấu hiệu dựa trên lợi nhuận cần đọc lại báo cáo gốc",
            "detail": "; ".join(("Năm " if i == 0 else "năm ") + f"{nam}: {text}" for i, (nam, _, text) in enumerate(checks))}


def _restated_sign(audit: dict, record: dict | None = None, pb_history: dict | None = None) -> dict:
    """Số liệu so sánh được trình bày lại (owner, 21/12/2026; Đọc BCTC IV.1, HAG 2019): on when the latest audited annual statements read
    title a comparative column "(trình bày lại)" or speak of điều chỉnh hồi tố, or a newer half-year read whole restates its figures; the
    years before are shown and do not turn it on."""
    label = "Số liệu so sánh được trình bày lại"
    years = audit.get("years") or []
    if not years:
        return {"id": "restated_comparatives", "label": label, "flag": None,
                "detail": "Chưa đọc báo cáo năm đã kiểm toán (lượt 20:00 đọc dần từ CafeF, tối đa 30 báo cáo một đêm)"}

    def text(y: dict, first: bool, name: str = "BCTC năm") -> str:
        r, full = y.get("restated"), y.get("restated_full")
        if full is not None:  # Thuyết minh Số liệu so sánh (owner, 21/12/2026): the whole file read
            head = f"{name} {y['nam']} (đọc trọn {full['so_trang']} trang): "
            if not full["beyond_eps"]:
                return head + (f"chỉ trình bày lại lãi trên cổ phiếu (trang {', '.join(map(str, full['eps_pages']))})" if full["eps_pages"]
                               else "không thấy trang nào ghi trình bày lại")
            out = head + f"trình bày lại ở trang {', '.join(map(str, full['pages']))}"
            out += "".join(f"; “{q['line']}” (trang {q['page']})" for q in full["lines"])
            out += _adjustment_text(full.get("dieu_chinh"))
            if first and pb_history is not None:
                out += _restated_pb(full.get("dieu_chinh"), int(y["nam"]) - 1, record, pb_history)
            note = full["note"]
            return out + (f". Thuyết minh số liệu so sánh (trang {_pages(note['pages'])}): “{note['text']}”" if note
                          else ". Không thấy thuyết minh mang tên Số liệu so sánh")
        if r is None:
            return f"{name} {y['nam']}: chưa giữ trang nào để đọc"
        if not r["found"]:
            return f"{name} {y['nam']}: không thấy chữ trình bày lại"
        return (f"{name} {y['nam']}: “{r['line']}” (trang {r['page']})"
                + (" (chưa đọc trọn báo cáo; lượt 20:00 đọc dần, 4 bản một đêm)" if first else ""))

    latest, full = years[0].get("restated"), years[0].get("restated_full")
    flag = full["beyond_eps"] if full is not None else None if latest is None else latest["found"]
    # Bật khi bán niên mới hơn (owner, 21/12/2026): the latest reviewed half-year after the latest annual statements, read whole
    half = next(iter(audit.get("ban_nien") or []), None)
    half = half if half is not None and int(half["nam"]) > int(years[0]["nam"]) else None
    if half is not None and (half.get("restated_full") or {}).get("beyond_eps"):
        flag = True
    return {"id": "restated_comparatives", "label": label, "flag": flag,
            "rule": "BCTC năm đã kiểm toán gần nhất đã đọc ghi cột số liệu so sánh là “trình bày lại” hoặc nói điều chỉnh hồi tố (đọc trang báo "
                    "cáo kiểm toán và báo cáo kết quả kinh doanh trong 20 trang đầu, CafeF): số năm trước đã công bố bị sửa, có khi do sai sót "
                    "hay trích lập dự phòng thiếu (HAG: vốn chủ 31/12/2019 từ 16.808 tỷ còn 11.751 tỷ). So số đầu năm với số cuối năm của BCTC "
                    "năm trước và đọc thuyết minh số liệu so sánh; P/B tính trên vốn chủ chưa trình bày lại thì thấp giả. VNDirect chỉ giữ một "
                    "bản số mỗi kỳ, nên không thấy được số trước và sau khi sửa. Có chữ đó thì lượt 20:00 đọc trọn báo cáo (OCR, 4 bản một "
                    "đêm) để giữ nguyên văn thuyết minh số liệu so sánh; báo cáo chỉ trình bày lại lãi trên cổ phiếu (tính lại theo VAS 30 khi "
                    "phát hành cổ phiếu thưởng, trả cổ tức bằng cổ phiếu hay trích quỹ khen thưởng) thì không bật. Bảng điều chỉnh (số đã trình bày, "
                    "điều chỉnh, số trình bày lại) chỉ ghi dòng vốn chủ, lợi nhuận chưa phân phối, LNTT, LNST cộng khớp (số đã trình bày + "
                    "điều chỉnh = số trình bày lại), giữ nguyên số in và đơn vị trang ghi. BCTC bán niên đã soát xét gần nhất, khi mới hơn BCTC năm, "
                    "cũng được đọc trọn (sau báo cáo năm, chung 4 bản một đêm) và bật dấu hiệu khi sửa số không chỉ lãi trên cổ phiếu",
            "detail": "; ".join(([text(half, True, "BCTC bán niên 6 tháng")] if half is not None else [])
                                + [text(y, i == 0) for i, y in enumerate(years)])}


SCOPE_KINDS = {"phuong_phap": "Đổi cách hợp nhất một công ty", "ra": "Công ty con rời tập đoàn", "vao": "Thêm công ty con"}


def _scope_sign(scope: dict) -> dict:
    """Đổi phạm vi hợp nhất (owner, 26/12/2026; market/scope_changes): the company's own sentence, so that a revenue that fell while the
    profit rose (FPT 2026, FPT Telecom no longer consolidated in full) is not read as the business shrinking."""
    id_, label = "consolidation_scope", "Đổi phạm vi hợp nhất"
    rule = ("báo cáo tài chính hợp nhất đã lưu có câu nói đổi phương pháp hợp nhất, một công ty không còn là công ty con hoặc trở thành công ty con, "
            "với ngày sau ngày đầu của quý cùng kỳ năm trước: doanh thu, lợi nhuận, tài sản so với cùng kỳ không còn cùng phạm vi, nên tăng giảm có thể "
            "chỉ do thêm bớt công ty; bật không có nghĩa báo cáo sai. Câu trích giữ nguyên văn, kể cả lỗi đọc bản quét. Chỉ nhận các câu viết theo những "
            "cách đó và có ghi ngày, nên không thấy chưa chắc là không có; ứng dụng không ước lượng quy mô của công ty thêm bớt, xem ở báo cáo")

    def named(doc: dict) -> str:
        return f"{doc['tieu_de']}, công bố {_dmy(doc['ngay'])}"
    if scope["doc"] is None:
        return {"id": id_, "label": label, "flag": None, "rule": rule,
                "detail": "Chưa lưu báo cáo tài chính hợp nhất nào để đọc (lượt 20:00 lấy từ CafeF hoặc trang công ty)"}
    if not scope["changes"]:
        return {"id": id_, "label": label, "flag": False, "rule": rule,
                "detail": f"Không thấy câu nào nói đổi phạm vi hợp nhất trong {scope['read']} báo cáo đã lưu (mới nhất: {named(scope['doc'])})"}

    def text(c: dict) -> str:
        day = _dmy(c["ngay"]) if c["ngay"] else "ngày đọc từ bản quét không chắc, xem báo cáo"
        more = f", cũng nhắc ở trang {_pages(c['trang_khac'])}" if c["trang_khac"] else ""
        out = f"{SCOPE_KINDS[c['loai']]} ({day}): “{c['cau']}” ({named(c['van_ban'])}, trang {c['trang']}{more}"
        out += "; chữ đọc từ bản quét)" if c["van_ban"]["ocr"] else ")"
        if c["cung_phuong_phap"]:
            out += (f". Số cùng kỳ tính theo cùng cách hợp nhất nằm ở trang {c['cung_phuong_phap']} của báo cáo này: dùng số đó để so tăng giảm")
        return out
    return {"id": id_, "label": label, "flag": True, "rule": rule, "detail": "; ".join(text(c) for c in scope["changes"])}


REVISIONS_SHOWN = 8


def _revised_sign(revisions: list[dict]) -> dict:
    """Số đã công bố bị sửa (owner, 21/12/2026; market/statement_revisions, logged since 22/11/2026): on when VNDirect changed a closed
    period's figure on a watched line between two reads, newest seen first; a revised equity names the P/B."""
    from investment_agent.market.statement_revisions import FLOOR, LINES, SHARE
    label = "Số đã công bố bị sửa"
    rule = (f"kỳ đã đóng (không phải kỳ mới nhất) có số thay đổi giữa hai lần đọc VNDirect, lệch trên {_num(SHARE * 100, 0)}% và trên "
            f"{_bn(FLOOR)}, ở LNST công ty mẹ, LNTT, vốn chủ, dự phòng phải thu và hàng tồn kho, doanh thu, giá vốn, lợi nhuận gộp (ghi từ "
            "22/11/2026, trong hai năm mỗi lần đọc lại): có thể do điều chỉnh hồi tố hoặc nguồn sửa lỗi nhập; đọc thuyết minh số liệu so sánh và "
            "báo cáo kiểm toán")
    if not revisions:
        return {"id": "published_revised", "label": label, "flag": False, "rule": rule,
                "detail": "Chưa thấy kỳ đã đóng nào bị VNDirect sửa số (ghi từ 22/11/2026)"}

    def text(r: dict) -> str:
        when = f"năm {r['period']}" if r["kind"] == "years" else f"quý {r['period'][-1]}/{r['period'][:4]}"
        seen = date.fromisoformat(r["seen_on"])
        return f"{when}, {LINES.get(r['line'], r['line'])}: {_bn(Decimal(r['old']))} → {_bn(Decimal(r['new']))} (thấy {seen:%d/%m/%Y})"

    rows = sorted(revisions, key=lambda r: r["seen_on"], reverse=True)
    detail = "; ".join(text(r) for r in rows[:REVISIONS_SHOWN])
    detail = detail[0].upper() + detail[1:] + (f"; và {len(rows) - REVISIONS_SHOWN} lần sửa khác" if len(rows) > REVISIONS_SHOWN else "")
    if any(r["line"] == "equity" for r in rows):
        detail += ". Vốn chủ đã bị sửa: P/B tính trên số cũ không còn đúng"
    return {"id": "published_revised", "label": label, "flag": True, "rule": rule, "detail": detail}


def _signed_dots(x: Decimal) -> str:
    return ("+" if x > 0 else "−" if x < 0 else "") + _dots(abs(x))


def _unit_name(table: dict) -> str:
    return UNIT_NAMES.get(table["unit"], "đơn vị trang không ghi") if table["unit"] else "đơn vị trang không ghi"


def _adjustment_text(table: dict | None) -> str:
    """Bảng điều chỉnh (owner, 21/12/2026): the rows that add up, as printed, and the watched rows that do not."""
    if not table or not (table["rows"] or table["unread"]):
        return ""
    rows = [f"{r['label']} {_dots(Decimal(r['old'])) if int(r['old']) >= 0 else '−' + _dots(-Decimal(r['old']))} → "
            f"{_dots(Decimal(r['new'])) if int(r['new']) >= 0 else '−' + _dots(-Decimal(r['new']))} (điều chỉnh {_signed_dots(Decimal(r['adj']))}, "
            f"trang {r['page']})" for r in table["rows"]]
    if table["unread"]:
        rows.append("không cộng khớp nên không ghi (chữ OCR có thể lệch): "
                    + ", ".join(f"{u['label']} (trang {u['page']})" for u in table["unread"]))
    return f". Bảng điều chỉnh ({_unit_name(table)}): " + "; ".join(rows)


def _restated_pb(table: dict | None, year: int, record: dict | None, pb_history: dict) -> str:
    """P/B tính lại theo vốn chủ đã sửa (owner, 21/12/2026): the Định giá board's P/B at the end of the comparative year rests on
    VNDirect's equity (reference.metrics: year-end close × shares ÷ equity); when that equity is exactly one of the table's two figures,
    in the table's unit, the P/B on the other is the same price and shares over it. Otherwise nothing is worked out."""
    row = next((r for r in (table or {}).get("rows") or [] if r["key"] == "equity"), None)
    if row is None or not table.get("unit") or int(row["old"]) <= 0 or int(row["new"]) <= 0:
        return ""
    old, new, pb = Decimal(row["old"]), Decimal(row["new"]), pb_history.get(year)
    vnd = ((record or {}).get("years") or {}).get(str(year), {}).get("equity")
    if pb is None or vnd is None:
        return f". Chưa có P/B cuối năm {year} trên bảng Định giá (thiếu giá cuối năm hoặc vốn chủ), nên không tính lại"
    held = (Decimal(str(vnd)) / table["unit"]).quantize(Decimal(1), ROUND_HALF_UP)
    change = (new - old) / old
    moved = f" (vốn chủ {'tăng' if change > 0 else 'giảm'} {_pct(abs(change), 2)} khi trình bày lại)" if change else ""
    if held == new:
        return (f". P/B cuối năm {year} trên bảng Định giá {_ratio(pb)}, tính trên vốn chủ VNDirect bằng số trình bày lại; theo vốn chủ đã "
                f"trình bày trước khi sửa thì P/B là {_ratio(pb * new / old)}{moved}")
    if held == old:
        return (f". P/B cuối năm {year} trên bảng Định giá {_ratio(pb)}, tính trên vốn chủ VNDirect bằng số đã trình bày trước khi sửa; theo "
                f"vốn chủ trình bày lại thì P/B là {_ratio(pb * old / new)}{moved}")
    return f". Vốn chủ VNDirect cuối năm {year} khác cả hai số của bảng điều chỉnh, nên không tính lại P/B"


def _restated_note(signs: list[dict], audit: dict | None, y: int) -> list[dict]:
    """Vốn chủ thay đổi ngoài lợi nhuận names the statements of year y or y + 1 that restate their comparative figures (owner, 21/12/2026),
    the half-years of those years too: a half-year restates the equity at the year-end before it (owner, 21/12/2026)."""
    def restating(part: str) -> list[dict]:
        return [r for r in (audit or {}).get(part) or [] if int(r["nam"]) in (y, y + 1) and (r.get("restated") or {}).get("found")
                and (r.get("restated_full") or {}).get("beyond_eps", True)]
    annual, halves = restating("years"), restating("ban_nien")
    found = annual + halves
    if not found:
        return signs
    names = " và ".join(([f"BCTC năm {', '.join(r['nam'] for r in annual)}"] if annual else [])
                        + ([f"BCTC bán niên 6 tháng {', '.join(r['nam'] for r in halves)}"] if halves else []))
    note = (f". {names} trình bày lại số liệu so sánh (trang {', '.join(str(r['restated']['page']) for r in found)}): "
            "phần còn lại có thể là điều chỉnh hồi tố, hoặc VNDirect giữ số trước hay sau khi trình bày lại; đọc thuyết minh số liệu so sánh")
    for r in found:  # Bảng điều chỉnh (21/12/2026): the equity row read from the table, as printed
        table = (r.get("restated_full") or {}).get("dieu_chinh") or {}
        for row in (x for x in table.get("rows") or [] if x["key"] == "equity"):
            note += f"; bảng điều chỉnh ghi {row['label']} {_signed_dots(Decimal(row['adj']))} {_unit_name(table)} (trang {row['page']})"
    return [{**s, "detail": s["detail"] + note} if s["id"] == "equity_outside_profit" and s["flag"] is not None else s for s in signs]


def _review_sign(audit: dict) -> dict:
    """Kết luận soát xét bán niên (owner, 13/12/2026; market/audit_opinions): the auditor's conclusion on the newest reviewed half-year
    statements read, with the one before; it comes months before the next annual opinion."""
    label = "Kết luận soát xét bán niên không phải chấp nhận toàn phần"
    halves = audit.get("ban_nien") or []
    if not halves:
        return {"id": "review_opinion", "label": label, "flag": None,
                "detail": "Chưa đọc BCTC bán niên đã soát xét (lượt 20:00 đọc dần từ CafeF, cùng lượt với báo cáo năm)"}
    latest, head = halves[0], "6 tháng đầu năm "
    detail = "; ".join(_audit_year(h, REVIEW_KINDS, head) for h in halves)
    if latest.get("kind") in AUDIT_MODIFIED and latest.get("quote"):
        detail += f". Đoạn kết luận {head}{latest['nam']}: “{latest['quote']}”"
    return {"id": "review_opinion", "label": label, "flag": None if latest.get("kind") is None else latest["kind"] in AUDIT_MODIFIED,
            "rule": "kết luận soát xét BCTC bán niên gần nhất đã đọc là ngoại trừ, trái ngược hoặc từ chối đưa ra kết luận (đọc trang báo cáo soát "
                    "xét trong 20 trang đầu BCTC bán niên trên CafeF); thường báo trước ý kiến kiểm toán của cả năm",
            "detail": detail}


def report_quality(record: dict | None, sector: str | None, ratios: dict | None = None, bank: dict | None = None,
                   statements: dict | None = None, legal: dict | None = None, audit: dict | None = None,
                   quarters: dict | None = None, esop: list[dict] | None = None, esop_hints: list[dict] | None = None,
                   people: dict | None = None, insider: dict | None = None, esop_news: list[dict] | None = None,
                   leadership: dict | None = None, revisions: list[dict] | None = None, pb_history: dict | None = None,
                   scope: dict | None = None) -> dict:
    """Chất lượng báo cáo with its signs grouped by the five forensic steps (steps). esop: the owner's entered ESOP issues
    (domain/esop.validate_entries), for the ESOP cost sign of every sector; esop_hints: years with an ESOP result report on VNDirect
    but no issue entered (market/esop_news.esop_hints); neither, no sign. people: the stored holders and officers (data/company, VNDirect),
    for the ownership signs of every sector; none kept, no sign. insider: the stored HOSE notices (data/insider) and esop_news the stored
    ESOP news (data/esop-news, its "tin"), with esop, for the sign on insiders selling around an ESOP issue; no notices kept, no sign.
    leadership: the stored changes of chair or CEO (data/personnel-news), with the quarters of `quarters` or, for a financial ticker,
    `statements`, for the Đổi lãnh đạo sign of every sector; none kept, no sign. revisions: market/statement_revisions.read_revisions of the
    ticker, for Số đã công bố bị sửa of every sector; None, no sign. pb_history: the Định giá board's year-end P/B (reference.metrics),
    for the P/B on the restated and the earlier equity; None, not said. scope: market/scope_changes.stored_scope_changes of the ticker, for
    Đổi phạm vi hợp nhất of every sector; None, no sign."""
    basis = _fiscal_basis(audit, quarters, sector)
    if basis:  # Chất lượng báo cáo theo năm tài chính (owner, 23/12/2026)
        own_record, own_quarters = _fiscal_inputs(record, quarters, basis)
        out = _quality(own_record, sector, ratios, bank, statements, legal, audit, own_quarters, pb_history, profit_quarters=quarters)
        out = _note_gaps(_fiscal_words(out, basis), record, basis)
        out = _note_source(out, own_record["annual"], (record or {}).get("notes_fiscal_bctc") or {})
    else:
        out = _year_note_gaps(_quality(record, sector, ratios, bank, statements, legal, audit, quarters, pb_history), record)
        out = _goodwill_page(out, record)
    if people is not None:  # Mức cô đặc sở hữu (owner, 15/12/2026): every sector
        out = {**out, "signs": out["signs"] + _ownership_signs(people, sector)}
    if insider is not None:  # Bán ra quanh đợt ESOP (owner, 15/12/2026): every sector
        out = {**out, "signs": out["signs"] + [_esop_rebalance_sign(insider, esop or [], esop_news or [])]}
    if leadership is not None:  # Đổi lãnh đạo (owner, 15/12/2026; CGBA buổi 3): every sector
        figures = (quarters or {}).get("quarters") or (statements or {}).get("quarters") or {}
        out = {**out, "signs": out["signs"] + [_leadership_sign(leadership, figures)]}
    if scope is not None:  # Đổi phạm vi hợp nhất (owner, 26/12/2026): every sector
        out = {**out, "signs": out["signs"] + [_scope_sign(scope)]}
    if revisions is not None:  # Số đã công bố bị sửa (owner, 21/12/2026): every sector
        out = {**out, "signs": out["signs"] + [_revised_sign(revisions)]}
    if esop or esop_hints:
        sign = _esop_sign(esop or [], _lines(record or {}), esop_hints or [])
        out = {**out, "signs": out["signs"] + ([sign] if sign else [])}
    # Ghi chú năm tài chính (owner, 23/12/2026): years are VNDirect's calendar years; said when the company's own year ends elsewhere
    from investment_agent.market.audit_opinions import fiscal_note
    note = _fiscal_basis_note(basis) if basis else fiscal_note((audit or {}).get("fiscal_year_end"))
    return {**out, "steps": forensic_steps(out["signs"]), "fiscal_note": note}


# Chất lượng báo cáo theo năm tài chính (owner, 23/12/2026): a general company whose own year ends at the end of a quarter other than
# December (SBT 30/06) is judged on its own years, built from four quarters (Chế độ Năm tài chính), and the signs that read the year's last
# quarter read the quarter its books close in. The quarters are renamed to the company's year, the signs run on them, and the quarters they
# name are named back as on the calendar; "quý N" becomes "quý N NTC". The audited-statement signs keep their own years and the stored quarters.
_AUDIT_SIGNS = frozenset({"audit_opinion", "review_opinion", "audited_profit", "restated_comparatives"})


def _fiscal_basis(audit: dict | None, quarters: dict | None, sector: str | None) -> dict | None:
    end = (audit or {}).get("fiscal_year_end")
    if not end or quarters is None or sector in FINANCIAL or (end["ngay"], end["thang"]) == (31, 12) or end["thang"] % 3:
        return None
    return {"ngay": end["ngay"], "thang": end["thang"]}


def _fiscal_inputs(record: dict | None, quarters: dict, end: dict) -> tuple[dict, dict]:
    from investment_agent.market.fundamentals_vndirect import ANNUAL, COSTS
    from investment_agent.valuation.statement_table import fiscal_quarters, year_figures
    own = fiscal_quarters(quarters.get("quarters") or {}, end)
    years = year_figures(own)
    annual = {y: {name: str(-Decimal(f[src])) if src in COSTS else f[src] for src, name in ANNUAL.items() if f.get(src) is not None}
              for y, f in years.items()}
    shift = 12 - end["thang"]  # a day moved by the months from the year's end to December falls in the calendar year of its own year

    def moved(day: str) -> str:
        y, m = int(day[:4]), int(day[5:7]) + shift
        return f"{y + (m - 1) // 12}-{(m - 1) % 12 + 1:02d}{day[7:]}"
    notes = fiscal_quarters((record or {}).get("notes_quarters") or {}, end)  # Thuyết minh theo năm tài chính (23/12/2026)
    sales = fiscal_quarters((record or {}).get("notes_quarters_sale") or {}, end)
    for y, row in annual.items():
        close = notes.get(f"{y}-Q4") or {}
        row.update({k: close[k] for k in ("cash_on_hand", "cash_notes_total") if k in close})
        four = [notes.get(f"{y}-Q{j}") or {} for j in (1, 2, 3, 4)]
        for k in ("fin_interest", "fin_dividends", "fin_bond_interest"):
            if all(k in q for q in four):
                row[k] = format(sum(Decimal(q[k]) for q in four).normalize(), "f")
        if (got := ((record or {}).get("notes_fiscal_bctc") or {}).get(y)) and "fin_interest" not in row:
            row["fin_received_bctc"] = got["received"]
        caps = [sales.get(f"{y}-Q{j}") for j in (1, 2, 3, 4)]
        if None not in caps:
            row["fin_sale_cap"] = format(sum(Decimal(c) for c in caps).normalize(), "f")
    rec = {**(record or {}), "annual": annual}
    if (record or {}).get("share_issues") is not None:
        rec["share_issues"] = [{**i, "date": moved(i["date"])} for i in record["share_issues"]]
    statements = {**quarters, "quarters": own, "years": years, "years_conflicts": [], "years_checked": [],
                  "quarter_end_close": fiscal_quarters(quarters.get("quarter_end_close") or {}, end),
                  "year_end_close": {p[:4]: c for p, c in fiscal_quarters(quarters.get("quarter_end_close") or {}, end).items() if p.endswith("-Q4")}}
    return rec, statements


def _fiscal_text(text: str, end: dict) -> str:
    import re
    from investment_agent.valuation.statement_table import calendar_quarter

    def named(m: re.Match) -> str:
        y, j = calendar_quarter(int(m[2]), int(m[1]), end)
        return f"Q{j}/{y}"
    text = re.sub(r"\b(?:Q|[Qq]uý )([1-4])/(\d{4})\b", named, text)
    return re.sub(r"\b([Qq]uý) ([1-4])\b(?! NTC)", lambda m: f"{m[1]} {m[2]} NTC", text)


def _fiscal_words(out: dict, end: dict) -> dict:
    def sign(s: dict) -> dict:
        if s.get("id") in _AUDIT_SIGNS:
            return s
        return {**s, **{k: _fiscal_text(s[k], end) for k in ("detail", "rule") if isinstance(s.get(k), str)}}
    f = out.get("f_score")
    if f and f.get("criteria"):
        f = {**f, "criteria": [sign(c) for c in f["criteria"]]}
    return {**out, "signs": [sign(s) for s in out["signs"]], "f_score": f}


def _year_note_gaps(out: dict, record: dict | None) -> dict:
    """Kiểm thuyết minh năm (owner, 23/12/2026): a year of the notes left out because it differs from VNDirect's annual statements says by
    how much (fundamentals_vndirect: notes_years_off)."""
    import re
    off = (record or {}).get("notes_years_off") or {}

    def fix(s: dict) -> dict:
        m = re.search(r"năm (\d{4})", s.get("detail") or "")
        if s.get("flag") is not None or not m or not (s.get("detail") or "").startswith("Thiếu thuyết minh"):
            return s
        y, block = m[1], {"cash_on_hand": "cash", "one_off_investment_gain": "fin"}.get(s["id"])
        gap = (off.get(y) or {}).get(block) if block else None
        if not gap:
            return s
        a, b = Decimal(gap["notes"]), Decimal(gap["vndirect"])
        what = ("ghi tiền và tương đương tiền" if block == "cash" else "cộng") + f" {_bn(a)}, BCTC năm VNDirect {_bn(b)} (lệch {_bn(abs(a - b))})"
        lead = "thuyết minh (Vietcap)" if block == "cash" else "các phần doanh thu tài chính của thuyết minh (Vietcap)"
        return {**s, "detail": f"Năm {y}: {lead} {what}: không dùng thuyết minh năm này"}

    return _note_source({**out, "signs": [fix(s) for s in out["signs"]]}, (record or {}).get("annual") or {}, (record or {}).get("notes_years_bctc") or {})


def _note_source(out: dict, annual: dict, texts: dict) -> dict:
    """Where a year's interest and dividends came from when they are the audited statement's own note's."""
    import re

    def source(s: dict) -> dict:  # Thuyết minh doanh thu tài chính từ kho toàn văn BCTC (owner, 23/12/2026)
        m = re.match(r"Năm (\d{4}): lãi từ hoạt động đầu tư", s.get("detail") or "")
        row = annual.get(m[1] if m else "", {})
        if s.get("id") not in ("one_off_investment_gain",) or not m or m[1] not in texts or "fin_received_bctc" not in row \
                or all(row.get(k) is not None for k in ONE_OFF_NOTES):
            return s
        t = texts[m[1]]
        where = f"thuyết minh doanh thu tài chính, BCTC năm {t['nam']} đã kiểm toán, trang {t['trang']}" + (
            "; bằng số Vietcap" if t.get("cach") == "vietcap" else "")
        return {**s, "detail": s["detail"].replace(" (thuyết minh) ", f" ({where}) ", 1)}
    return {**out, "signs": [source(s) for s in out["signs"]]}


_GAP_WHY = {"lech": "lệch {what} VNDirect cùng quý", "thieu": "thuyết minh chưa có đủ số", None: "thuyết minh chưa có quý này"}


def _note_gaps(out: dict, record: dict | None, end: dict) -> dict:
    """The notes a June company's year lacks, said by quarter: which were left out and why (fundamentals_vndirect.note_quarters_off)."""
    import re
    from investment_agent.valuation.statement_table import calendar_quarter
    kept, off = (record or {}).get("notes_quarters") or {}, (record or {}).get("notes_quarters_off") or {}

    def why(y: int, block: str, keys: tuple, ns: tuple, what: str) -> str | None:
        said: dict[str, list[str]] = {}  # reason → quarters, in the order first met
        for n in ns:
            cy, j = calendar_quarter(y, n, end)
            p = f"{cy}-Q{j}"
            if all(k in (kept.get(p) or {}) for k in keys):
                continue
            reason = _GAP_WHY.get((off.get(p) or {}).get(block), _GAP_WHY[None]).format(what=what)
            said.setdefault(reason, []).append(f"Q{j}/{cy}")
        return ", ".join(f"{', '.join(qs)} {reason}" for reason, qs in said.items()) or None

    def fix(s: dict) -> dict:
        m = re.search(r"năm (\d{4})", s.get("detail") or "")
        if s.get("flag") is not None or not m:
            return s
        y = int(m[1])
        if s["id"] == "one_off_investment_gain" and s["detail"].startswith("Thiếu thuyết minh"):
            text = why(y, "fin", ("fin_interest", "fin_dividends", "fin_bond_interest"), (1, 2, 3, 4), "doanh thu tài chính")
            if text:
                return {**s, "detail": f"Năm {y}: không cộng được lãi tiền gửi, cho vay, cổ tức của năm tài chính từ thuyết minh (Vietcap): {text}"}
        if s["id"] == "cash_on_hand" and s["detail"].startswith("Thiếu thuyết minh"):
            text = why(y, "cash", ("cash_on_hand", "cash_notes_total"), (4,), "tiền và tương đương tiền")
            if text:
                return {**s, "detail": f"Năm {y}: không có tiền mặt tại quỹ của quý chốt sổ từ thuyết minh (Vietcap): {text}"}
        return s
    return {**out, "signs": [fix(s) for s in out["signs"]]}


def _fiscal_basis_note(end: dict) -> str:
    from investment_agent.valuation.statement_table import calendar_quarter
    day = f"{end['ngay']:02d}/{end['thang']:02d}"
    first, last = calendar_quarter(2025, 1, end), calendar_quarter(2025, 4, end)
    return (f"Năm tài chính của công ty kết thúc {day}: các năm ở đây là năm tài chính dựng từ 4 quý VNDirect, đặt tên theo năm kết thúc "
            f"(năm 2025 = Q{first[1]}/{first[0]}–Q{last[1]}/{last[0]}); quý N NTC là quý thứ N của năm tài chính (quý 4 NTC = Q{last[1]}, "
            "quý chốt sổ); quý ghi dạng Qn/năm là quý dương lịch. Ý kiến kiểm toán và đối chiếu lợi nhuận theo BCTC từng năm.")


# Năm có số mâu thuẫn (owner, 23/12/2026): the years each multi-year sign reads, back from the latest; a year VNDirect gives two different
# figures for one line (two annual reports for the year, dated 30/06 and 31/12) keeps none, and a sign it leaves unassessed names it
CONFLICT_WINDOWS = {"interest_cover_weak": 4, "leverage_rising": 3, "liquidity_falling": 3, "dividends_over_profit": 2, "net_debt_ebitda_high": 0, "borrowed_dividends": 3, "debt_funded_capex": 3}


def _conflict_note(signs: list[dict], statements: dict | None, y: int) -> list[dict]:
    years = {int(c["period"]) for c in (statements or {}).get("years_conflicts", []) if str(c.get("period", "")).isdigit()}
    out = []
    for s in signs:
        back = CONFLICT_WINDOWS.get(s["id"])
        hit = sorted(t for t in years if back is not None and y - back <= t <= y)
        if s.get("flag") is None and hit:
            s = {**s, "detail": f"{s['detail']}; năm {', '.join(map(str, hit))} VNDirect có số mâu thuẫn (hai số khác nhau cho cùng một dòng, "
                                "không chọn số nào)"}
        out.append(s)
    return out


def _quality(record: dict | None, sector: str | None, ratios: dict | None, bank: dict | None, statements: dict | None, legal: dict | None,
             audit: dict | None, quarters: dict | None, pb_history: dict | None = None, profit_quarters: dict | None = None) -> dict:
    """statements: the bank's stored VNDirect statements (data/statements-financial), for its off-balance sign; none, no sign.
    legal: market/indirect_notes.legal_matters of the ticker's stored statements, for the dispute sign of every sector; none, no sign.
    audit: market/audit_opinions.audit_view of the ticker, for the auditor's opinion sign of every sector; none, no sign.
    quarters: the non-financial ticker's stored VNDirect statements (data/statements), for the fourth-quarter signs; none, no sign."""
    a = _lines(record or {})
    checks = _profit_checks(audit, a, quarters if profit_quarters is None else profit_quarters)  # Lợi nhuận đối chiếu BCTC (13/12/2026)
    matched = {int(nam) for nam, r, _ in checks if r == "match" and nam.isdigit()}
    extra = (_q4_signs(quarters, sector) + ([_funding_sign(quarters, sector)] if quarters is not None else [])
             + ([_legal_sign(legal)] if legal is not None else [])
             + ([_supply_sign(legal["supply"])] if legal is not None and "supply" in legal else [])  # Nợ tài trợ chuỗi cung ứng (18/12/2026)
             + ([_review_sign(audit), _audit_sign(audit), _audited_profit_sign(checks), _restated_sign(audit, record, pb_history)] if audit is not None else []))
    if sector in FINANCIAL:
        # Lỗ nhiều năm liền for banks, securities firms and insurers too (owner, 13/12/2026): point e applies to every listed company
        years = [y for y, row in a.items() if "profit" in row]
        loss = [_loss_sign(a, max(years), matched)] if years else []
        if not ratios or not ratios.get("quarters") or ratios.get("kind") not in HEALTH:
            return {"applicable": True, "reason": "Chưa có chỉ số ngành từ VNDirect (chờ lần cập nhật sau)", "f_score": None, "signs": loss + extra,
                    "note": None}
        bank_signs = [_contingent_sign(statements), _cookie_sign(statements, bank)] if statements else []  # Hộp bánh dự phòng (13/12/2026)
        signs = (bank_signs if ratios["kind"] == "bank" else []) + loss
        if ratios["kind"] == "securities" and statements:  # Lãi đánh giá lại (14/12/2026)
            signs = [_reval_profit_sign(statements), _afs_hidden_sign(statements)] + signs
        return {"applicable": True, "reason": None, "f_score": _health(ratios, (record or {}).get("share_issues"), bank), "signs": signs + extra,
                "note": None}
    years = [y for y, row in a.items() if "profit" in row]
    if not years:
        return {"applicable": True, "reason": "Chưa có số liệu báo cáo chi tiết (chờ lần cập nhật sau)", "f_score": None, "signs": extra, "note": None}
    y = max(years)
    return {"applicable": True, "reason": None, "f_score": _f_score(a, (record or {}).get("share_issues"), y),
            "signs": _conflict_note(_restated_note(_signs(a, y), audit, y) + ([_borrowed_dividend_sign(quarters), _debt_funded_sign(quarters)] if quarters is not None else []),
                                    quarters, y) + [_issue_outflow_sign(a[y], a.get(y - 1, {}), y, sector), _loss_sign(a, y, matched)] + extra,
            "note": NOTES.get(sector)}
