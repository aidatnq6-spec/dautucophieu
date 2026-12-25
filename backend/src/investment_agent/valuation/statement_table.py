"""Bảng số tài chính: quarterly and yearly tables of a non-financial company from VNDirect's statements, with the derived lines
and their checks. Nothing is estimated: a line whose parts are missing has no value.

Derived lines (đồng; costs shown negative):
- LN HĐKD lõi = gross profit − selling − administrative expenses. EBIT = profit before tax + interest expense. EBITDA = EBIT +
  depreciation. Margins over net revenue; growth against the same quarter a year before, or the year before.
- FCFF = operating cash flow + interest expense × (1 − effective tax rate) + capital spending (negative), the tax rate being the
  period's tax ÷ profit before tax, 0 % when profit before tax is not positive (no tax, no shield); no value when the rate falls
  outside 0–100 %.
- Years: market capitalisation = the year's last unadjusted close (VNDirect, from 2013) × that year-end's shares (charter capital ÷
  10,000 đ par), as the market valued it then; no value without both; net debt = short + long borrowings − cash − short-term financial investments; EV =
  capitalisation + net debt + non-controlling interests; P/E on parent profit, P/B on parent equity (equity − non-controlling
  interests), EV/EBITDA, EV/revenue, FCFF yield = FCFF ÷ EV, ROE = parent profit ÷ average parent equity of the year and the one
  before.
- Quarters: the same block at the quarter's last unadjusted close × that quarter-end's shares and balance sheet; P/E, EV/EBITDA,
  EV/revenue, FCFF yield and ROE on the four quarters to it (ROE over the average parent equity of the quarter and the same quarter a
  year before); none when one of the four quarters is missing.
- Banks and securities firms (kind): only a scale and valuation block, by quarter (four quarters to it) and by year: market cap,
  parent equity, book value per share, P/B, P/E, ROE; banks add capitalisation ÷ profit before provisions and ÷ total operating
  income, securities firms borrowings ÷ equity and capitalisation ÷ operating revenue, insurers capitalisation ÷ net premium,
  investments (cash, short and long-term financial investments) ÷ equity, and the insurance and investment results (four quarters
  in the quarterly view); the insurance result only where the parts add up to profit before tax, listed as a check where they do
  not. No net debt, EV, EBITDA or FCFF.
- Tài sản cố định (25/11/2026), non-financial companies, after the cash flow lines: period-end balances of tangible fixed assets (net,
  at cost, accumulated depreciation), intangibles, investment property and construction in progress; wear = accumulated depreciation ÷
  cost; construction in progress ÷ net tangible assets; capital spending ÷ depreciation and revenue ÷ average net tangible assets
  (quarters: four quarters to it over the average of the quarter's end and the same quarter a year before; years: the year over the
  average of its end and the year before's). Balances only: the source has no additions or transfers of the notes.
- Tăng trưởng kép 3 năm (14/12/2026), under revenue and parent profit: (the period ÷ three years before)^(1/3) − 1 (quarters: four quarters
  against the four to the same quarter three years before); blank unless both are above zero.
- Phân bổ EBIT (14/12/2026), after EBITDA: interest, tax and profit after tax (minority interests included) as shares of EBIT, which they
  add up to (quarters: four quarters to it); blank when EBIT is not positive.
- Phân rã ROE (DuPont, 14/12/2026), non-financial companies, after the valuation block: parent profit ÷ revenue, revenue ÷ average total
  assets, average total assets ÷ average parent equity (averages as ROE's; quarters on the four quarters to it), whose product is ROE,
  and the factor whose log moved most against a year before (none across a loss).
- Điểm Z (15/12/2026), non-financial companies, after DuPont: the CGBA lesson's Altman 4 biến (market value of equity), Altman 5 biến
  and Taffler, each with its zone by the lesson's cut-offs (quarters: revenue, profit before tax and interest over four quarters, the
  quarter-end balance sheet and close); blank without a part, Altman without a close or retained earnings.
- Summary: the last four quarters and today's close.
Checks (more than 0.5 % apart): gross profit against revenue − cost of sales; four quarters against the year for revenue, parent
profit, depreciation, capital spending and operating cash flow; parent profit against the free Vnstock statements; net = cost +
accumulated depreciation for tangible and intangible fixed assets and investment property.
"""

from decimal import ROUND_HALF_UP, Decimal

_Q2, _Q4 = Decimal("0.01"), Decimal("0.0001")
TOLERANCE = Decimal("0.005")
PAR = Decimal(10000)  # đồng per share: charter capital ÷ par = shares at the period's end
NEGATIVE = {"deductions", "cogs", "selling", "admin", "fin_expense", "interest", "tax", "tax_current", "tax_deferred"}
P_AND_L = [
    ("g", "Doanh thu"), ("gross_revenue", "Doanh thu bán hàng", "money", 0), ("deductions", "Các khoản giảm trừ", "money", 1),
    ("revenue", "Doanh thu thuần", "money", 0), ("revenue_yoy", "% so cùng kỳ", "pct", 1),
    ("revenue_cagr3", "Tăng trưởng kép 3 năm (CAGR)", "pct", 1), ("cogs", "Giá vốn hàng bán", "money", 0),
    ("gross_profit", "Lợi nhuận gộp", "money", 0), ("gross_profit_yoy", "% so cùng kỳ", "pct", 1), ("gross_margin", "Biên gộp", "pct", 1),
    ("gross_margin_vs_avg", "Biên gộp so với trung bình 4 năm trước (điểm %)", "pct", 1), ("deductions_share", "Giảm trừ ÷ doanh thu bán hàng", "pct", 1),
    ("g", "Chi phí hoạt động"), ("selling", "Chi phí bán hàng", "money", 1), ("admin", "Chi phí quản lý doanh nghiệp", "money", 1),
    ("core_profit", "LN HĐKD lõi", "money", 0),
    ("g", "Tài chính và khác"), ("fin_income", "Doanh thu tài chính", "money", 1), ("fin_expense", "Chi phí tài chính", "money", 1),
    ("interest", "trong đó: lãi vay", "money", 1), ("net_financial", "Lãi tài chính ròng", "money", 1),
    ("fin_expense_other", "Chi phí tài chính ngoài lãi vay", "money", 1), ("fin_cash_share", "Tiền thu lãi, cổ tức ÷ doanh thu tài chính", "pct", 1),
    ("associates", "LN liên doanh, liên kết", "money", 1), ("other_profit", "LN khác", "money", 1),
    ("other_income", "trong đó: thu nhập khác", "money", 1), ("other_expense", "chi phí khác", "money", 1),
    ("other_income_share", "Thu nhập khác ÷ lợi nhuận trước thuế", "pct", 1),
    ("pbt", "Lợi nhuận trước thuế", "money", 0), ("pbt_margin", "Biên LNTT (lợi nhuận trước thuế ÷ doanh thu thuần)", "pct", 1),
    ("npat", "LNST hợp nhất (cả cổ đông không kiểm soát)", "money", 1),
    ("minority_profit", "trong đó: cổ đông không kiểm soát", "money", 1), ("minority_profit_share", "Phần LNST thuộc cổ đông không kiểm soát", "pct", 1),
    ("npat_parent", "LNST công ty mẹ", "money", 0), ("npat_parent_yoy", "% so cùng kỳ", "pct", 1),
    ("npat_parent_cagr3", "Tăng trưởng kép 3 năm (CAGR)", "pct", 1),
    ("net_margin", "Biên ròng", "pct", 1),
    ("g", "EBIT · EBITDA"), ("ebit", "EBIT", "money", 0), ("ebit_margin", "Biên EBIT", "pct", 1), ("depreciation", "Khấu hao", "money", 1),
    ("ebitda", "EBITDA", "money", 0), ("ebitda_yoy", "% so cùng kỳ", "pct", 1), ("ebitda_margin", "Biên EBITDA", "pct", 1),
    ("g", "Phân bổ EBIT: lãi vay + thuế TNDN + LNST = EBIT"), ("interest_to_ebit", "Lãi vay ÷ EBIT", "pct", 1),
    ("tax_to_ebit", "Thuế TNDN ÷ EBIT", "pct", 1), ("npat_to_ebit", "LNST (cả cổ đông không kiểm soát) ÷ EBIT", "pct", 1),
    # EBIT chia cho ai (owner, 25/12/2026; bài Cấu trúc vốn): the profit after tax parted into cash dividends and what is kept
    ("dividends_to_ebit", "trong đó cổ tức tiền đã trả ÷ EBIT", "pct", 2), ("kept_to_ebit", "trong đó giữ lại (LNST − cổ tức tiền) ÷ EBIT", "pct", 2),
    # Bài Các phương pháp phân tích BCTC (owner, 22/12/2026), so sánh dọc: each cost over net revenue, and its change on a year before
    ("g", "Kết cấu theo doanh thu thuần (so sánh dọc)"), ("cogs_share", "Giá vốn ÷ doanh thu thuần", "pct", 1),
    ("cogs_share_pts", "so cùng kỳ (điểm %)", "pct", 1), ("selling_share", "Chi phí bán hàng ÷ doanh thu thuần", "pct", 1),
    ("selling_share_pts", "so cùng kỳ (điểm %)", "pct", 1), ("admin_share", "Chi phí quản lý doanh nghiệp ÷ doanh thu thuần", "pct", 1),
    ("admin_share_pts", "so cùng kỳ (điểm %)", "pct", 1), ("interest_share", "Chi phí lãi vay ÷ doanh thu thuần", "pct", 1),
    ("fin_other_share", "Chi phí tài chính ngoài lãi vay ÷ doanh thu thuần", "pct", 1), ("core_margin", "LN HĐKD lõi ÷ doanh thu thuần", "pct", 1),
    ("sga_to_gross", "Chi phí bán hàng + quản lý ÷ lợi nhuận gộp (đệm lãi gộp)", "pct", 1),
    ("g", "Dòng tiền"), ("cfo", "Lưu chuyển tiền từ HĐKD", "money", 0), ("cfi", "Lưu chuyển tiền từ hoạt động đầu tư", "money", 0),
    ("cff", "Lưu chuyển tiền từ hoạt động tài chính", "money", 0), ("net_cash_flow", "Lưu chuyển tiền thuần trong kỳ", "money", 1),
    ("cash_begin", "Tiền và tương đương tiền đầu kỳ", "money", 1), ("cash_fx", "Ảnh hưởng của thay đổi tỷ giá", "money", 1),
    ("cash_end", "Tiền và tương đương tiền cuối kỳ", "money", 1), ("cash_pattern", "Mẫu dấu CFO · CFI · CFF", "text", 1), ("capex", "Mua sắm TSCĐ (capex)", "money", 1),
    ("fcff", "FCFF", "money", 0),
]
FIXED = [
    ("g", "Tài sản cố định"), ("ppe_net", "TSCĐ hữu hình (còn lại)", "money", 0), ("ppe_gross", "Nguyên giá TSCĐ hữu hình", "money", 1),
    ("ppe_depreciation", "Hao mòn lũy kế TSCĐ hữu hình", "money", 1), ("intangible_net", "TSCĐ vô hình (còn lại)", "money", 0),
    ("property_net", "BĐS đầu tư (còn lại)", "money", 0), ("goodwill", "Lợi thế thương mại", "money", 0),
    ("goodwill_to_equity", "Lợi thế thương mại ÷ vốn chủ công ty mẹ", "pct", 1), ("goodwill_amort", "Phân bổ lợi thế thương mại (dòng tiền)", "money", 1),
    ("cip", "Chi phí XDCB dở dang", "money", 0),
    ("ppe_wear", "Mức hao mòn TSCĐ hữu hình", "pct", 1), ("cip_to_ppe", "XDCB ÷ TSCĐ hữu hình", "pct", 1),
    ("capex_to_depreciation", "Capex ÷ khấu hao", "x", 1), ("ppe_turnover", "Vòng quay TSCĐ hữu hình", "x", 1),
]
FIXED_RATIOS = ("ppe_wear", "cip_to_ppe", "capex_to_depreciation", "ppe_turnover", "prepaid_to_assets", "prepaid_to_pbt", "goodwill_to_equity",
                "st_debt_share", "avg_rate", "icr", "cash_to_st_debt", "parent_to_capital", "nci_share", "gross_margin_vs_avg", "deductions_share",
                "fin_cash_share", "etr", "tax_paid_share", "eps_ratio", "interest_paid_share", "other_income_share",
                "minority_profit_share", "deferred_tax_share", "eps_to_par", "nwc", "nwc_turnover", "eps_gap", "cash_pattern")
PER_SHARE = [
    ("g", "Trên mỗi cổ phiếu"), ("eps", "EPS cơ bản (báo cáo)", "vnd", 0), ("eps_same_growth", "EPS % so cùng kỳ (cùng cơ sở cổ phiếu, BCTC kiểm toán)", "pct", 1), ("eps_lag", "LNST công ty mẹ tăng nhanh hơn EPS cùng cơ sở (điểm %)", "pct", 1), ("growth_chain", "Chuỗi doanh thu → LNST → EPS", "text", 1), ("eps_implied", "LNST công ty mẹ ÷ cổ phiếu cuối kỳ", "vnd", 1),
    ("eps_ratio", "EPS báo cáo ÷ phần tự tính", "x", 1),
    ("eps_gap", "LNST công ty mẹ ngoài EPS (quỹ khen thưởng, phúc lợi; chênh do cổ phiếu bình quân)", "money", 1), ("eps_to_par", "EPS ÷ mệnh giá 10.000 đ", "pct", 1), ("convertible_bonds", "Trái phiếu chuyển đổi", "money", 1),
]
TAX = [
    ("g", "Thuế TNDN"), ("tax_current", "Thuế TNDN hiện hành", "money", 1), ("tax_deferred", "Thuế TNDN hoãn lại", "money", 1),
    ("deferred_tax_share", "Thu nhập thuế hoãn lại ÷ LNST (âm: chi phí)", "pct", 1), ("etr", "Thuế suất thực tế", "pct", 1), ("tax_paid_share", "Thuế đã nộp ÷ chi phí thuế", "pct", 1),
    ("deferred_tax_assets", "Tài sản thuế thu nhập hoãn lại", "money", 1), ("deferred_tax_liabilities", "Thuế thu nhập hoãn lại phải trả", "money", 1),
]
EQUITY = [
    ("g", "Vốn chủ sở hữu"), ("charter_capital", "Vốn góp", "money", 0), ("share_premium", "Thặng dư vốn cổ phần", "money", 1),
    ("treasury_shares", "Cổ phiếu quỹ", "money", 1), ("equity_fx", "Chênh lệch tỷ giá hối đoái", "money", 1), ("dev_fund", "Quỹ đầu tư phát triển", "money", 1),
    ("retained", "LNST chưa phân phối", "money", 1), ("nci", "Lợi ích cổ đông không kiểm soát", "money", 1),
    ("parent_to_capital", "Vốn chủ công ty mẹ ÷ vốn góp", "x", 1), ("nci_share", "Lợi ích cổ đông không kiểm soát ÷ vốn chủ", "pct", 1),
    ("equity_other", "Thay đổi vốn chủ ngoài lợi nhuận", "money", 0),
]
DEBT = [
    ("g", "Nợ vay"), ("st_debt", "Vay ngắn hạn", "money", 0), ("lt_debt", "Vay dài hạn", "money", 0), ("st_debt_share", "Tỷ trọng vay ngắn hạn", "pct", 1),
    ("avg_rate", "Lãi suất vay bình quân", "pct", 1), ("icr", "Khả năng trả lãi (EBIT ÷ lãi vay)", "x", 1),
    ("interest_paid", "Tiền lãi vay đã trả (dòng tiền)", "money", 1), ("interest_paid_share", "Lãi vay đã trả ÷ chi phí lãi vay", "pct", 1),
    ("accrued_st", "Chi phí phải trả ngắn hạn", "money", 1), ("accrued_lt", "Chi phí phải trả dài hạn", "money", 1),
    ("cash_to_st_debt", "(Tiền + đầu tư tài chính ngắn hạn) ÷ vay ngắn hạn", "x", 1), ("net_borrowing", "Vay thuần trong kỳ (dòng tiền)", "money", 1),
    ("fx_unrealised", "Lãi, lỗ tỷ giá chưa thực hiện (dòng tiền)", "money", 1),
    ("redeemable_preferred", "Cổ phiếu ưu đãi ghi là nợ phải trả", "money", 1), ("preferred_equity", "Cổ phiếu ưu đãi trong vốn chủ", "money", 1),
]
# Cấu trúc vốn (owner, 23/12/2026; bài Chỉ số cấu trúc vốn HPG): borrowings that bear interest over total equity (with non-controlling
# interests, as the lesson takes it), net of cash and short-term investments, the long-term part over equity and assets, and the years
# of EBITDA to repay the net borrowings (four quarters in the quarterly view). Blank without a line or a positive equity or EBITDA.
CAPITAL = [("g", "Cấu trúc vốn (nợ chịu lãi)"),
           ("debt_equity_book", "D/E (nợ chịu lãi ÷ vốn chủ)", "x", 1),
           ("net_debt_equity", "Nợ vay ròng ÷ vốn chủ (âm: tiền nhiều hơn nợ vay)", "x", 1),
           ("lt_debt_equity", "Vay dài hạn ÷ vốn chủ", "x", 1),
           ("lt_debt_assets", "Vay dài hạn ÷ tổng tài sản", "pct", 1),
           ("net_debt_ebitda", "Nợ vay ròng ÷ EBITDA (năm trả hết nợ gốc)", "x", 1)]
# Vì sao nợ vay ròng đổi (owner, 25/12/2026; bài Chỉ số cấu trúc vốn HPG): the change of net borrowings over the year and over three years,
# each cash flow line with its effect on them (+ raises), and what they do not explain (companies and assets bought or sold, lending,
# currency, a line the source lacks) in a row of its own. The rows add up to the change.
_ND_ROWS = (("nd_change", "Nợ vay ròng tăng (+), giảm (−)", 0), ("nd_cfo", "Do dòng tiền kinh doanh", 1), ("nd_capex", "Do CAPEX", 1),
            ("nd_dividends", "Do cổ tức tiền", 1), ("nd_issue", "Do phát hành, mua lại cổ phiếu", 1),
            ("nd_other", "Phần còn lại (mua, bán công ty và tài sản, cho vay, tỷ giá…)", 1))
NET_DEBT_CHANGE = [("g", "Vì sao nợ vay ròng đổi trong năm"), *((k, label, "money", i) for k, label, i in _ND_ROWS),
                   ("g", "Vì sao nợ vay ròng đổi, cộng 3 năm (năm đó và hai năm trước)"), *((f"{k}3", f"{label}, 3 năm", "money", i) for k, label, i in _ND_ROWS)]
CAPITAL_KEYS = ("debt_equity_book", "net_debt_equity", "lt_debt_equity", "lt_debt_assets", "net_debt_ebitda")
# Cổ tức tiền (owner, 23/12/2026; bài Cấu trúc vốn, mục tỷ lệ trả cổ tức): dividends paid in cash in the period (the cash flow
# statement, so often the year before's dividend) over the parent's profit after tax, and the part kept (1 − payout); four quarters in the
# quarterly view. Stock dividends are not in the line. Blank without the line or a positive profit.
DIVIDEND = [("g", "Cổ tức tiền"), ("dividends_cash", "Cổ tức tiền đã trả (lưu chuyển tiền tệ)", "money", 1),
            ("payout_cash", "Tỷ lệ trả cổ tức tiền (cổ tức đã trả ÷ LNST công ty mẹ)", "pct", 1),
            ("retention", "Tỷ lệ lợi nhuận giữ lại (1 − tỷ lệ trả cổ tức tiền)", "pct", 1)]
PAYOUT_KEYS = ("payout_cash", "retention")
# EBIT chia cho ai, three years added up (owner, 25/12/2026), in the yearly view: a year's cash dividend is mostly the year before's
SPLIT3 = [("g", "Phân bổ EBIT cộng 3 năm (năm đó và hai năm trước)"), ("interest_to_ebit3", "Lãi vay ÷ EBIT 3 năm", "pct", 1),
          ("tax_to_ebit3", "Thuế TNDN ÷ EBIT 3 năm", "pct", 1), ("dividends_to_ebit3", "Cổ tức tiền đã trả ÷ EBIT 3 năm", "pct", 1),
          ("kept_to_ebit3", "Giữ lại (LNST − cổ tức tiền) ÷ EBIT 3 năm", "pct", 1)]
PREPAID = [
    ("g", "Chi phí trả trước"), ("prepaid_st", "Chi phí trả trước ngắn hạn", "money", 1), ("prepaid_lt", "Chi phí trả trước dài hạn", "money", 1),
    ("prepaid_total", "Tổng chi phí trả trước", "money", 0), ("prepaid_to_assets", "Chi phí trả trước ÷ tổng tài sản", "pct", 1),
    ("prepaid_to_pbt", "Chi phí trả trước ÷ LNTT", "x", 1), ("prepaid_change", "Tăng, giảm chi phí trả trước (dòng tiền)", "money", 1),
]
# Khả năng thanh toán (owner, 22/12/2026; bài Chỉ số thanh khoản HPG): the four liquidity ratios at the period's end, a time series in
# the yearly view as the lesson reads it; the quarterly Chỉ số tài chính (VNDirect) table keeps its own. Blank without a line or a
# positive current liabilities.
LIQUIDITY = [("g", "Khả năng thanh toán"),
             ("current_ratio", "Thanh toán hiện hành (tài sản ngắn hạn ÷ nợ ngắn hạn)", "x", 1),
             ("quick_ratio", "Thanh toán nhanh ((tài sản ngắn hạn − tồn kho) ÷ nợ ngắn hạn)", "x", 1),
             ("cash_ratio", "Thanh toán bằng tiền (tiền ÷ nợ ngắn hạn)", "x", 1),
             ("immediate_ratio", "Thanh toán tức thời ((tiền + đầu tư ngắn hạn) ÷ nợ ngắn hạn)", "x", 1)]
LIQUIDITY_KEYS = ("current_ratio", "quick_ratio", "cash_ratio", "immediate_ratio")
# Vốn lưu động ròng (owner, 22/12/2026; bài Báo cáo kết quả kinh doanh): current assets less current liabilities at the period's end, the
# money turning in the business cycle, and the revenue it turns (four quarters in the quarterly table); no turnover when it is not positive
WORKING = [("g", "Vốn lưu động ròng"), ("nwc", "Vốn lưu động ròng (tài sản ngắn hạn − nợ ngắn hạn)", "money", 0),
           ("nwc_turnover", "Vòng quay vốn lưu động ròng (doanh thu thuần ÷ vốn lưu động ròng)", "x", 1)]
# Bộ chỉ số hoạt động (owner, 22/12/2026; bài Vòng quay tài sản và chu kỳ tạo tiền): balances averaged over the period's end and a year
# before (a flow over a balance), 365 days; DSO on customer receivables, DPO on short-term trade payables over cost of sales (the purchases
# are not reported); CCC = DIO + DSO − DPO. Vòng quay phải thu, phải trả (bài Chỉ số hoạt động HPG, 22/12/2026): times a year, 365 ÷ the days.
ACTIVITY = [("g", "Chỉ số hoạt động (số dư bình quân, 365 ngày)"),
            ("inventory_turnover", "Vòng quay hàng tồn kho (giá vốn ÷ tồn kho bình quân)", "x", 1),
            ("receivables_turnover", "Vòng quay phải thu (doanh thu ÷ phải thu khách hàng bình quân)", "x", 1),
            ("payables_turnover", "Vòng quay phải trả (giá vốn ÷ phải trả bình quân)", "x", 1),
            ("dio", "Số ngày tồn kho (DIO = tồn kho bình quân ÷ giá vốn × 365)", "days", 1),
            ("dso", "Số ngày thu tiền (DSO = phải thu khách hàng bình quân ÷ doanh thu × 365)", "days", 1),
            ("dpo", "Số ngày trả người bán (DPO = phải trả bình quân ÷ giá vốn × 365)", "days", 1),
            ("ccc", "Chu kỳ chuyển đổi tiền mặt (CCC = DIO + DSO − DPO)", "days", 1)]
ACTIVITY_KEYS = ("inventory_turnover", "receivables_turnover", "payables_turnover", "dio", "dso", "dpo", "ccc")
DAYS = Decimal(365)
_Q1 = Decimal("0.1")
# (net, at cost, accumulated depreciation, label) for the check net = cost + accumulated depreciation
FIXED_BALANCES = (("ppe_net", "ppe_gross", "ppe_depreciation", "TSCĐ hữu hình"), ("intangible_net", "intangible_gross", "intangible_amortisation", "TSCĐ vô hình"),
                  ("property_net", "property_gross", "property_depreciation", "BĐS đầu tư"))
SCALE = [
    ("g", "Quy mô và định giá"), ("market_cap", "Vốn hoá", "money", 0), ("debt", "Nợ vay", "money", 1),
    ("cash_like", "Tiền và đầu tư tài chính ngắn hạn", "money", 1), ("net_debt", "Nợ ròng", "money", 0), ("ev", "EV", "money", 0),
    ("pe", "P/E", "x", 0), ("pb", "P/B", "x", 0), ("pb_ex_goodwill", "P/B loại lợi thế thương mại", "x", 0), ("ev_ebitda", "EV/EBITDA", "x", 0), ("ev_revenue", "EV/Doanh thu", "x", 0),
    ("fcff_yield", "Lợi suất FCFF", "pct", 0), ("roe", "ROE", "pct", 0), ("debt_to_equity", "Vay / vốn chủ", "x", 0),
]
# Phân rã ROE (DuPont), CGBA buổi 1 (14/12/2026): ROE = margin × asset turnover × leverage, each tied to a strategy (efficiency, scale,
# finance); their product is the ROE above. The driver: the factor whose log moved most against a year before, with its direction.
DUPONT = [
    ("g", "Phân rã ROE (DuPont): ROE = biên ròng × vòng quay tài sản × đòn bẩy"),
    ("dupont_margin", "Biên ròng (LNST công ty mẹ ÷ doanh thu thuần)", "pct", 1),
    ("asset_turnover", "Vòng quay tổng tài sản (doanh thu thuần ÷ tổng tài sản bình quân)", "x", 1),
    ("equity_multiplier", "Đòn bẩy (tổng tài sản bình quân ÷ vốn chủ công ty mẹ bình quân)", "x", 1),
    # DuPont 2 nhân tố (bài Phân tích DuPont, owner 22/12/2026): ROE = ROA × đòn bẩy, and how much the leverage adds
    ("dupont_roa", "ROA (LNST công ty mẹ ÷ tổng tài sản bình quân = biên ròng × vòng quay)", "pct", 1),
    ("dupont_roe", "ROE = ROA × đòn bẩy", "pct", 1), ("dupont_lift", "Phần ROE do đòn bẩy thêm vào (ROE − ROA, điểm %)", "pct", 1),
    ("dupont_driver", "Nhân tố đổi nhiều nhất so với một năm trước", "text", 1),
    ("strategy_focus", "Trọng tâm (doanh thu +10%: quy mô; biên gộp +1 điểm %: hiệu quả)", "text", 1),
]
# Trọng tâm chiến lược (owner, 15/12/2026; CGBA buổi 3 mục 5.1 và 6.1): a growing firm puts volume first (scale, the turnover), a mature
# one the margin (price, cost, product mix: efficiency); read from the sales growth and the gross margin change against a year before
FOCUS_SALES, FOCUS_MARGIN = Decimal("0.10"), Decimal("0.01")
FOCUS = {(True, True): "Cả hai", (True, False): "Quy mô", (False, True): "Hiệu quả", (False, False): "Chưa rõ"}
# Điểm Z, CGBA tệp 2.3c (owner, 15/12/2026): the lesson's three models with its weights and cut-offs; Altman 4 biến takes the market
# value of equity over total liabilities as the lesson does (Altman's Z'' takes book equity). Retained earnings are LNST chưa phân phối,
# which in Vietnam excludes profit moved to funds or paid as stock dividends, so they run lower than the models' retained earnings.
Z_SCORE = [
    ("g", "Điểm Z (nguy cơ phá sản)"),
    ("z_altman4", "Altman 4 biến (an toàn trên 2,6; nguy hiểm dưới 1,1)", "x", 1), ("z_altman4_zone", "vùng", "text", 1),
    ("z_altman5", "Altman 5 biến (an toàn từ 3,0; thận trọng từ 2,7; nguy hiểm dưới 1,8)", "x", 1), ("z_altman5_zone", "vùng", "text", 1),
    ("z_taffler", "Taffler (an toàn trên 0,3; nguy hiểm dưới 0,2)", "x", 1), ("z_taffler_zone", "vùng", "text", 1),
]
Z_KEYS = tuple(item[0] for item in Z_SCORE[1:])
ALTMAN4 = (Decimal("6.56"), Decimal("3.26"), Decimal("6.72"), Decimal("1.05"))  # working capital, retained, EBIT, market value
ALTMAN5 = (Decimal("1.2"), Decimal("1.4"), Decimal("3.3"), Decimal("0.6"), Decimal("0.999"))  # the same four, then revenue; all over assets
TAFFLER = (Decimal("0.53"), Decimal("0.13"), Decimal("0.18"), Decimal("0.16"))  # PBT ÷ CL, CA ÷ TL, CL ÷ TA, revenue ÷ TA
SAFE, CAUTION, GREY, DISTRESS = "an toàn", "thận trọng", "xám", "nguy hiểm"
Z_ZONES = {"z_altman4": ((Decimal("1.1"), DISTRESS), (Decimal("2.6"), GREY, True)),
           "z_altman5": ((Decimal("1.8"), DISTRESS), (Decimal("2.7"), GREY), (Decimal("3.0"), CAUTION)),
           "z_taffler": ((Decimal("0.2"), DISTRESS), (Decimal("0.3"), GREY, True))}
Z_FLOWS = ("revenue", "pbt", "interest")
CAGR_KEYS = ("revenue_cagr3", "npat_parent_cagr3")
EBIT_SPLIT_KEYS = ("interest_to_ebit", "tax_to_ebit", "npat_to_ebit", "dividends_to_ebit", "kept_to_ebit")
SPLIT3_KEYS = ("interest_to_ebit3", "tax_to_ebit3", "dividends_to_ebit3", "kept_to_ebit3")
DUPONT_KEYS = ("dupont_margin", "asset_turnover", "equity_multiplier", "dupont_roa", "dupont_roe", "dupont_lift", "dupont_driver", "strategy_focus")
DUPONT_NAMES = {"dupont_margin": "Biên", "asset_turnover": "Vòng quay", "equity_multiplier": "Đòn bẩy"}
_FIN_HEAD = [("g", "Quy mô và định giá"), ("market_cap", "Vốn hoá", "money", 0), ("parent_equity", "Vốn chủ công ty mẹ", "money", 0),
             ("bvps", "Giá trị sổ sách / cổ phiếu", "vnd", 0), ("pb", "P/B", "x", 0), ("pe", "P/E", "x", 0), ("roe", "ROE", "pct", 0)]
# Banks and securities firms: borrowing is their trade, so net debt, EV, EBITDA and FCFF say nothing; their block stands alone.
# Ngoại bảng ngân hàng (29/11/2026): period-end balances off the balance sheet, each as the source gives it, and two of them over gross
# loans; none added together (whether credit commitments include L/C could not be checked).
OFF_BALANCE = [("g", "Ngoại bảng (nợ tiềm tàng và cam kết)"), ("offbal_contingent", "Nghĩa vụ nợ tiềm ẩn (bảo lãnh)", "money", 0),
               ("offbal_loan_guarantee", "Bảo lãnh vay vốn", "money", 1), ("offbal_other_guarantee", "Bảo lãnh khác", "money", 1),
               ("offbal_lc", "Cam kết trong nghiệp vụ L/C", "money", 0), ("offbal_credit", "Cam kết tín dụng", "money", 0),
               ("offbal_fx", "Cam kết trong giao dịch hối đoái", "money", 0), ("offbal_other", "Cam kết khác", "money", 0),
               ("contingent_to_loans", "Nghĩa vụ nợ tiềm ẩn / dư nợ cho vay", "pct", 0), ("credit_to_loans", "Cam kết tín dụng / dư nợ cho vay", "pct", 0)]
OFF_BALANCE_KEYS = tuple(item[0] for item in OFF_BALANCE[1:8])
FIN_SCALE = {"bank": _FIN_HEAD + [("p_ppop", "Vốn hoá / LN trước dự phòng", "x", 0), ("p_toi", "Vốn hoá / Tổng thu nhập hoạt động", "x", 0)]
             + OFF_BALANCE,
             "securities": _FIN_HEAD + [("debt_to_equity", "Vay / vốn chủ", "x", 0), ("p_revenue", "Vốn hoá / Doanh thu hoạt động", "x", 0),
                                        ("g", "Lãi đánh giá lại (FVTPL, AFS)"),
                                        ("fvtpl_reval_net", "Lãi đánh giá lại FVTPL ròng (chưa thực hiện)", "money", 0),
                                        ("fvtpl_reval_share", "Lãi đánh giá lại FVTPL ròng ÷ LNTT", "pct", 1),
                                        ("afs_oci", "Đánh giá lại AFS (thu nhập toàn diện khác)", "money", 1)],
             "insurance": _FIN_HEAD + [("p_premium", "Vốn hoá / Doanh thu phí bảo hiểm thuần", "x", 0),
                                       ("investments_to_equity", "Danh mục đầu tư / vốn chủ", "x", 0),
                                       ("ins_result", "Kết quả kinh doanh bảo hiểm", "money", 0), ("fin_profit", "Lợi nhuận hoạt động tài chính", "money", 0)]}
FIN_FLOW_ROWS = {"ins_result", "fin_profit", "fvtpl_reval_net", "afs_oci"}  # money over the period: four quarters in the quarterly view
INS_PARTS = ("ins_result", "fin_profit", "other_ops", "other_profit", "associates_before", "associates")
SUMMED = (("revenue", "Doanh thu thuần"), ("npat_parent", "LNST công ty mẹ"), ("depreciation", "Khấu hao"), ("capex", "Capex"),
          ("cfo", "Lưu chuyển tiền từ HĐKD"), ("ppop", "LN trước dự phòng"), ("operating_income", "Tổng thu nhập hoạt động"),
          ("operating_revenue", "Doanh thu hoạt động"), ("net_premium", "Doanh thu phí bảo hiểm thuần"),
          ("fin_profit", "Lợi nhuận hoạt động tài chính"))


def _d(v) -> Decimal | None:
    return None if v is None else Decimal(str(v))


def _money(v: Decimal | None) -> str | None:
    return None if v is None else format(v.quantize(Decimal(1), ROUND_HALF_UP).normalize(), "f") if v != 0 else "0"


def _ratio(a: Decimal | None, b: Decimal | None, q: Decimal = _Q4, positive: bool = False) -> str | None:
    if a is None or b is None or b == 0 or (positive and (b <= 0 or a <= 0)):
        return None
    return str((a / b).quantize(q, ROUND_HALF_UP))


def _sum(*parts) -> Decimal | None:
    return None if any(p is None for p in parts) else sum(parts, Decimal(0))


def _minority(f: dict) -> Decimal:
    return _d(f.get("minority_equity")) or _d(f.get("minority_equity_outside")) or Decimal(0)  # an absent line is none reported


def _parent_equity(f: dict) -> Decimal | None:
    equity = _d(f.get("equity"))
    if equity is None:
        return None
    return equity - (_d(f.get("minority_equity")) or Decimal(0))  # before 2015 non-controlling interests sat outside equity


def _derived(f: dict) -> dict[str, Decimal | None]:
    g = {k: _d(v) for k, v in f.items()}
    out = dict(g)
    gp, sell, adm = g.get("gross_profit"), g.get("selling"), g.get("admin")
    out["core_profit"] = None if None in (gp, sell, adm) else gp - sell - adm
    out["fvtpl_reval_net"] = fvtpl_reval_net(f)
    out["ebit"] = _sum(g.get("pbt"), g.get("interest"))
    out["ebitda"] = _sum(out["ebit"], g.get("depreciation"))
    pbt, tax, cfo, capex, interest = g.get("pbt"), g.get("tax"), g.get("cfo"), g.get("capex"), g.get("interest")
    # a loss before tax pays no tax: rate 0%, the whole interest added back (owner, 16/12/2026)
    rate = Decimal(0) if pbt is not None and pbt <= 0 else tax / pbt if pbt is not None and tax is not None else None
    out["fcff"] = None if rate is None or not 0 <= rate <= 1 or None in (cfo, capex, interest) else cfo + interest * (1 - rate) + capex
    return out


def _block_signed(v: Decimal | None, total: Decimal | None) -> Decimal | None:
    """A part of an FVTPL block read by the sign of the block's total: a block written negative (losses as negatives) is turned round; in a
    positive block a negative part is a reversal and stays negative."""
    if v is None or total is None:
        return None
    return -v if total < 0 else v


def fvtpl_reval_net(f: dict) -> Decimal | None:
    """A securities firm's net unrealised FVTPL revaluation of a period (Lãi đánh giá lại, 14/12/2026): the increase less the decrease, each
    read by its block's total (VNDirect 700041 in 700039, 700048 in 700046); none without the four lines."""
    up = _block_signed(_d(f.get("fvtpl_reval_up")), _d(f.get("fvtpl_gain")))
    down = _block_signed(_d(f.get("fvtpl_reval_down")), _d(f.get("fvtpl_loss")))
    return None if up is None or down is None else up - down


COST_SHARES = {"cogs_share": "cogs", "selling_share": "selling", "admin_share": "admin", "interest_share": "interest",
               "fin_other_share": None, "core_margin": "core_profit"}


# Bài Bộ chỉ số sinh lợi (owner, 22/12/2026): the gross profit pays the selling and administrative costs; from 80% of it eaten the
# cushion is thin, a small rise in costs makes an operating loss. Only a mark on the row, not a sign of Chất lượng báo cáo.
THIN_GROSS = Decimal("0.8")
EPS_LAG = Decimal("0.1")  # Chuỗi tăng trưởng (owner, 22/12/2026): from 10 points, profit has not reached each share
ROW_BENCHMARKS = {"sga_to_gross": {"side": "ceil", "value": str(THIN_GROSS),
                                   "text": "chi phí bán hàng + quản lý dưới 80% lợi nhuận gộp (từ 80% là lãi gộp mỏng)"},
                  "eps_lag": {"side": "ceil", "value": str(EPS_LAG),
                                  "text": "EPS cùng cơ sở tăng chậm hơn LNST công ty mẹ dưới 10 điểm % (từ 10 điểm: lợi nhuận không về tới cổ phiếu)"}}


def _profit_shares(d: dict, key: str) -> str | None:
    """Biên LNTT over net revenue, and the selling and administrative costs over a positive gross profit."""
    if key == "pbt_margin":
        revenue = d.get("revenue")
        return _ratio(d.get("pbt"), revenue) if revenue is not None and revenue > 0 else None
    gp, sell, adm = d.get("gross_profit"), d.get("selling"), d.get("admin")
    return None if None in (gp, sell, adm) or gp <= 0 else _ratio(sell + adm, gp)


def _cost_share(d: dict, key: str) -> Decimal | None:
    """A cost line (VNDirect gives costs positive) or the core profit over net revenue; none without both or a positive revenue."""
    revenue = d.get("revenue")
    if key == "fin_other_share":
        expense, interest = d.get("fin_expense"), d.get("interest")
        part = None if expense is None or interest is None else expense - interest
    else:
        part = d.get(COST_SHARES[key])
    return None if part is None or revenue is None or revenue <= 0 else part / revenue


def _prior(period: str) -> str:
    return f"{int(period[:4]) - 1}{period[4:]}"


def _part(periods: dict, keys: list[str], extra: dict[str, dict] | None = None, spec=P_AND_L) -> dict:
    d = {p: _derived(periods[p]) | (extra or {}).get(p, {}) for p in keys}
    def value(key, p):
        cur = d[p]
        if key.endswith("_yoy"):
            base = key[:-4]
            before = d.get(_prior(p)) or (_derived(periods[_prior(p)]) if _prior(p) in periods else None)
            a, b = cur.get(base), (before or {}).get(base)
            return None if a is None or b is None or b <= 0 else str(((a - b) / b).quantize(_Q4, ROUND_HALF_UP))
        if key in ("pbt_margin", "sga_to_gross"):
            return _profit_shares(cur, key)
        if key in COST_SHARES:
            v = _cost_share(cur, key)
            return None if v is None else str(v.quantize(_Q4, ROUND_HALF_UP))
        if key.endswith("_pts"):
            before = d.get(_prior(p)) or (_derived(periods[_prior(p)]) if _prior(p) in periods else None)
            a, b = _cost_share(cur, key[:-4]), _cost_share(before, key[:-4]) if before else None
            return None if a is None or b is None else str((a - b).quantize(_Q4, ROUND_HALF_UP))
        if key == "gross_margin":
            return _ratio(cur.get("gross_profit"), cur.get("revenue"))
        if key in ("net_margin", "ebit_margin", "ebitda_margin"):
            return _ratio(cur.get({"net_margin": "npat_parent", "ebit_margin": "ebit", "ebitda_margin": "ebitda"}[key]), cur.get("revenue"))
        if key in ("eps_same_growth", "eps_lag", "growth_chain") or key in ACTIVITY_KEYS or key in LIQUIDITY_KEYS or key in CAPITAL_KEYS or key in PAYOUT_KEYS:
            return cur.get(key)
        if key in ("pe", "pb", "pb_ex_goodwill", "ev_ebitda", "ev_revenue", "debt_to_equity"):
            return cur.get(key)
        if key in ("fcff_yield", "roe") or key in FIXED_RATIOS or key in DUPONT_KEYS or key in EBIT_SPLIT_KEYS or key in SPLIT3_KEYS or key in CAGR_KEYS or key in Z_KEYS:
            return cur.get(key)
        v = cur.get(key)
        return _money(-v if key in NEGATIVE and v is not None else v)
    rows = []
    for item in spec:
        if item[0] == "g":
            rows.append({"key": None, "label": item[1], "kind": "group", "indent": 0, "values": []})
        else:
            key, label, kind, indent = item
            rows.append({"key": key, "label": label, "kind": kind, "indent": indent, "values": [value(key, p) for p in keys],
                         **({"benchmark": ROW_BENCHMARKS[key]} if key in ROW_BENCHMARKS else {})})
    return {"periods": keys, "rows": rows}


def cap_at(f: dict, close: Decimal | None) -> Decimal | None:
    """Market value at a period's end: its close (thousand đồng) × its shares (charter capital ÷ par); none without both."""
    capital = _d(f.get("charter_capital"))
    return close * 1000 * (capital / PAR) if close is not None and capital is not None and capital > 0 else None


def _block(f: dict, close: Decimal | None, flows: dict[str, Decimal | None], parent_before: Decimal | None) -> dict:
    """Scale and valuation at a period's end: its close × its shares, its balance sheet, and the profit and cash of `flows`."""
    d = _derived(f)
    cap = cap_at(f, close)
    debt = _sum(d.get("st_debt"), d.get("lt_debt"))
    if debt is not None:  # Nợ chịu lãi (CGBA buổi 5, 18/12/2026): convertible bonds and preferred shares to buy back, none when not carried
        debt += sum((_d(f.get(k)) or Decimal(0) for k in ("convertible_bonds", "redeemable_preferred")), Decimal(0))
    cash_like = _sum(d.get("cash"), d.get("st_investments"))
    net = None if debt is None or cash_like is None else debt - cash_like
    ev = None if cap is None or net is None else cap + net + _minority(f)
    parent, npat, equity = _parent_equity(f), flows.get("npat_parent"), _d(f.get("equity"))
    goodwill = _d(f.get("goodwill"))
    return {"market_cap": cap,
            "pb_ex_goodwill": _ratio(cap, parent - goodwill, _Q2, positive=True) if parent is not None and goodwill is not None else None, "debt": debt, "cash_like": cash_like, "net_debt": net, "ev": ev,
            "debt_to_equity": _ratio(debt, equity, _Q2) if equity is not None and equity > 0 and debt is not None else None,
            "pe": _ratio(cap, npat, _Q2, positive=True), "pb": _ratio(cap, parent, _Q2, positive=True),
            "ev_ebitda": _ratio(ev, flows.get("ebitda"), _Q2, positive=True), "ev_revenue": _ratio(ev, flows.get("revenue"), _Q2, positive=True),
            "fcff_yield": _ratio(flows.get("fcff"), ev) if ev and ev > 0 and flows.get("fcff") is not None else None,
            "roe": _ratio(npat, (parent + parent_before) / 2)
            if npat is not None and parent is not None and parent_before is not None and parent + parent_before > 0 else None}


FLOWS = ("npat_parent", "ebitda", "revenue", "fcff")


def _fixed(f: dict, flows: dict[str, Decimal | None], before: dict | None) -> dict:
    """Ratios of fixed assets at a period's end; `flows` the capital spending, depreciation and revenue of the period (four quarters in the
    quarterly view), `before` the figures a year before for the average. Blank without a part or a positive divisor."""
    net, gross, dep, cip = (_d(f.get(k)) for k in ("ppe_net", "ppe_gross", "ppe_depreciation", "cip"))
    capex, depreciation, revenue = flows.get("capex"), flows.get("depreciation"), flows.get("revenue")
    net_before = _d((before or {}).get("ppe_net"))
    average = None if net is None or net_before is None else (net + net_before) / 2
    return {"ppe_wear": _ratio(abs(dep), gross) if dep is not None and gross is not None and gross > 0 else None,
            "cip_to_ppe": _ratio(cip, net) if cip is not None and net is not None and net > 0 else None,
            "capex_to_depreciation": _ratio(abs(capex), depreciation, _Q2) if capex is not None and depreciation is not None and depreciation > 0 else None,
            "ppe_turnover": _ratio(revenue, average, _Q2) if revenue is not None and average is not None and average > 0 else None}


def _average(f: dict, before: dict | None, key: str) -> Decimal | None:
    now, then = _d(f.get(key)), _d((before or {}).get(key))
    return None if now is None or then is None else (now + then) / 2


def _activity(f: dict, flows: dict[str, Decimal | None], before: dict | None) -> dict:
    """Bộ chỉ số hoạt động at a period's end: `flows` the revenue and cost of sales of the period (four quarters in the quarterly view),
    `before` the balances a year before for the averages; blank without a balance or a positive flow."""
    revenue, cogs = flows.get("revenue"), flows.get("cogs")
    cogs = None if cogs is None else abs(cogs)
    inventory, receivable, payable = (_average(f, before, k) for k in ("inventory", "ar_customers", "payables_st"))
    days = lambda balance, flow: None if balance is None or flow is None or flow <= 0 else balance / flow * DAYS  # noqa: E731
    dio, dso, dpo = days(inventory, cogs), days(receivable, revenue), days(payable, cogs)
    q = lambda v: None if v is None else str(v.quantize(_Q1, ROUND_HALF_UP))  # noqa: E731
    turn = lambda flow, balance: _ratio(flow, balance, _Q2) if flow is not None and flow > 0 and balance is not None and balance > 0 else None  # noqa: E731
    return {"inventory_turnover": _ratio(cogs, inventory, _Q2) if cogs is not None and inventory is not None and inventory > 0 else None,
            "receivables_turnover": turn(revenue, receivable), "payables_turnover": turn(cogs, payable),
            "dio": q(dio), "dso": q(dso), "dpo": q(dpo), "ccc": q(None if None in (dio, dso, dpo) else dio + dso - dpo)}


def _liquidity(f: dict) -> dict:
    """Khả năng thanh toán at a period's end (bài Chỉ số thanh khoản HPG, owner 22/12/2026)."""
    ca, inv, cash, sti, cl = (_d(f.get(k)) for k in ("current_assets", "inventory", "cash", "st_investments", "current_liabilities"))
    if cl is None or cl <= 0:
        return dict.fromkeys(LIQUIDITY_KEYS)
    of = lambda *parts: None if None in parts else _ratio(sum(parts, Decimal(0)), cl, _Q2)  # noqa: E731
    return {"current_ratio": of(ca), "quick_ratio": None if None in (ca, inv) else _ratio(ca - inv, cl, _Q2),
            "cash_ratio": of(cash), "immediate_ratio": of(cash, sti)}


def liquidity_by_year(years: dict) -> dict[str, dict]:
    """Khả năng thanh toán of every year as bao_cao_tai_chinh gives them, as in Bảng số tài chính."""
    names = {"current_ratio": "hien_hanh", "quick_ratio": "nhanh", "cash_ratio": "bang_tien", "immediate_ratio": "tuc_thoi"}
    return {y: {v: x[k] for k, v in names.items()} for y, x in ((y, _liquidity(f)) for y, f in years.items())}


def activity_by_year(years: dict) -> dict[str, dict]:
    """Bộ chỉ số hoạt động of every year as bao_cao_tai_chinh gives them (owner, 22/12/2026), as in Bảng số tài chính."""
    names = {"inventory_turnover": "vong_quay_ton_kho", "receivables_turnover": "vong_quay_phai_thu", "payables_turnover": "vong_quay_phai_tra", "dio": "so_ngay_ton_kho", "dso": "so_ngay_thu_tien", "dpo": "so_ngay_tra_nguoi_ban",
             "ccc": "chu_ky_tien_mat"}
    out = {}
    for y, f in years.items():
        x = _activity(f, {k: _d(f.get(k)) for k in ("revenue", "cogs")}, years.get(str(int(y) - 1)))
        out[y] = {v: x[k] for k, v in names.items()}
    return out


def _prepaid(f: dict, pbt: Decimal | None) -> dict:
    """Prepaid expenses at a period's end against total assets and the profit before tax of `pbt` (the period's, or four quarters')."""
    total, assets = _sum(_d(f.get("prepaid_st")), _d(f.get("prepaid_lt"))), _d(f.get("total_assets"))
    goodwill, parent = _d(f.get("goodwill")), _parent_equity(f)
    return {"goodwill_to_equity": _ratio(goodwill, parent) if goodwill is not None and parent is not None and parent > 0 else None,
            "prepaid_total": total,
            "prepaid_to_assets": _ratio(total, assets) if total is not None and assets is not None and assets > 0 else None,
            "prepaid_to_pbt": _ratio(total, pbt, _Q2) if total is not None and pbt is not None and pbt > 0 else None}


def _debt(f: dict, flows: dict[str, Decimal | None], before: dict | None) -> dict:
    """Borrowings at a period's end; `flows` the interest and EBIT of the period (four quarters in the quarterly view), `before` the period a
    year before for the average borrowings."""
    st, lt = _d(f.get("st_debt")), _d(f.get("lt_debt"))
    debt, cash_like = _sum(st, lt), _sum(_d(f.get("cash")), _d(f.get("st_investments")))
    debt_before = _sum(_d((before or {}).get("st_debt")), _d((before or {}).get("lt_debt"))) if before else None
    interest, ebit = flows.get("interest"), flows.get("ebit")
    average = None if debt is None or debt_before is None else (debt + debt_before) / 2
    return {"st_debt_share": _ratio(st, debt) if st is not None and debt is not None and debt > 0 else None,
            "avg_rate": _ratio(interest, average) if interest is not None and interest > 0 and average is not None and average > 0 else None,
            "icr": _ratio(ebit, interest, _Q2) if ebit is not None and interest is not None and interest > 0 else None,
            "cash_to_st_debt": _ratio(cash_like, st, _Q2) if cash_like is not None and st is not None and st > 0 else None,
            "net_borrowing": _sum(_d(f.get("borrow_in")), _d(f.get("borrow_out"))),
            "interest_paid_share": _paid_share(f)}


def _interest_debt(f: dict) -> Decimal | None:
    """Nợ chịu lãi at a period's end as Quy mô và định giá reads it: short and long borrowings, convertible bonds and preferred shares to
    buy back; none without the borrowings."""
    debt = _sum(_d(f.get("st_debt")), _d(f.get("lt_debt")))
    return None if debt is None else debt + sum((_d(f.get(k)) or Decimal(0) for k in ("convertible_bonds", "redeemable_preferred")), Decimal(0))


def _capital(f: dict, ebitda: Decimal | None) -> dict:
    """Cấu trúc vốn at a period's end (bài Chỉ số cấu trúc vốn HPG, owner 23/12/2026); `ebitda` the period's (four quarters' in the
    quarterly view)."""
    debt, lt, equity, assets = _interest_debt(f), _d(f.get("lt_debt")), _d(f.get("equity")), _d(f.get("total_assets"))
    cash_like = _sum(_d(f.get("cash")), _d(f.get("st_investments")))
    net = None if debt is None or cash_like is None else debt - cash_like
    over = lambda v, base: None if v is None or base is None or base <= 0 else _ratio(v, base, _Q2)  # noqa: E731
    return {"debt_equity_book": over(debt, equity), "net_debt_equity": over(net, equity), "lt_debt_equity": over(lt, equity),
            "lt_debt_assets": None if lt is None or assets is None or assets <= 0 else _ratio(lt, assets),
            "net_debt_ebitda": over(net, ebitda)}


def net_debt(f: dict) -> Decimal | None:
    """Nợ vay ròng at a period's end as Cấu trúc vốn reads it: borrowings that bear interest less cash and short-term investments."""
    debt, cash_like = _interest_debt(f), _sum(_d(f.get("cash")), _d(f.get("st_investments")))
    return None if debt is None or cash_like is None else debt - cash_like


def net_debt_change(years: dict, y: str, span: int) -> dict[str, Decimal | None]:
    """The change of net borrowings over the `span` years ending in y and its parts (keys of _ND_ROWS); all blank without both ends, CFO or
    capex. A dividend or share line the source lacks is blank and stays in the rest."""
    window = [years.get(str(int(y) - k)) or {} for k in range(span)]
    then, now = net_debt(years.get(str(int(y) - span)) or {}), net_debt(window[0])
    cfo, capex = (_sum(*(_d(f.get(k)) for f in window)) for k in ("cfo", "capex"))
    if None in (then, now, cfo, capex):
        return dict.fromkeys(k for k, _, _ in _ND_ROWS)
    paid, issued, bought = (_sum(*(_d(f.get(k)) for f in window)) for k in ("dividends_paid", "issue_cash", "buyback_cash"))
    parts = {"nd_cfo": -cfo, "nd_capex": -capex, "nd_dividends": None if paid is None else -paid,
             "nd_issue": None if issued is None and bought is None else -((issued or 0) + (bought or 0))}
    return {"nd_change": now - then, **parts, "nd_other": now - then - sum((v for v in parts.values() if v is not None), Decimal(0))}


def _net_debt_rows(years: dict) -> dict[str, dict]:
    return {y: {**net_debt_change(years, y, 1), **{f"{k}3": v for k, v in net_debt_change(years, y, 3).items()}} for y in years}


def net_debt_by_year(years: dict) -> dict[str, dict]:
    """Vì sao nợ vay ròng đổi of every year as bao_cao_tai_chinh gives it (owner, 25/12/2026), as in Bảng số tài chính, with three years."""
    names = {"nd_change": "doi", "nd_cfo": "kinh_doanh", "nd_capex": "capex", "nd_dividends": "co_tuc", "nd_issue": "phat_hanh", "nd_other": "con_lai"}
    one = lambda y, span: {names[k]: None if v is None else _money(v) for k, v in net_debt_change(years, y, span).items()}  # noqa: E731
    return {y: {**one(y, 1), "ba_nam": one(y, 3)} for y in years}


def capital_by_year(years: dict) -> dict[str, dict]:
    """Cấu trúc vốn of every year as bao_cao_tai_chinh gives them (owner, 23/12/2026), as in Bảng số tài chính, with EBIT ÷ interest."""
    names = {"debt_equity_book": "d_e", "net_debt_equity": "no_rong_von_chu", "lt_debt_equity": "vay_dai_han_von_chu",
             "lt_debt_assets": "vay_dai_han_tong_tai_san", "net_debt_ebitda": "no_rong_ebitda"}
    out = {}
    for y, f in years.items():
        d = _derived(f)
        x = _capital(f, d.get("ebitda"))
        interest = d.get("interest")
        out[y] = {v: x[k] for k, v in names.items()} | {
            "tra_lai": _ratio(d.get("ebit"), interest, _Q2) if d.get("ebit") is not None and interest is not None and interest > 0 else None}
    return out


def _dividends(f: dict, flows: dict[str, Decimal | None]) -> dict:
    """Cổ tức tiền of a period (owner, 23/12/2026): the period's dividends paid, and `flows` the dividends paid and parent profit the payout
    runs on (the period's, or four quarters')."""
    own, paid, profit = _d(f.get("dividends_paid")), flows.get("dividends_paid"), flows.get("npat_parent")
    payout = None if paid is None or profit is None or profit <= 0 else -paid / profit
    q = lambda v: None if v is None else str(v.quantize(_Q4, ROUND_HALF_UP))  # noqa: E731
    return {"dividends_cash": None if own is None else -own, "payout_cash": q(payout), "retention": q(None if payout is None else 1 - payout)}


def dividends_by_year(years: dict) -> dict[str, dict]:
    """Cổ tức tiền of every year as bao_cao_tai_chinh gives them (owner, 23/12/2026), as in Bảng số tài chính."""
    out = {}
    for y, f in years.items():
        x = _dividends(f, {k: _d(f.get(k)) for k in ("dividends_paid", "npat_parent")})
        out[y] = {"co_tuc_tien_da_tra": _money(x["dividends_cash"]), "ty_le_tra": x["payout_cash"], "ty_le_giu_lai": x["retention"]}
    return out


def _paid_share(f: dict) -> str | None:
    """The period's interest paid in cash against its interest expense (Lãi vay ghi nhận mà không trả, 14/12/2026); blank without a
    positive expense. Cash paid also holds capitalised interest, which the expense leaves out."""
    interest, paid = _d(f.get("interest")), _d(f.get("interest_paid"))
    return _ratio(abs(paid), interest) if paid is not None and interest is not None and interest > 0 else None


def _equity(f: dict, before: dict | None) -> dict:
    """Parent equity against charter capital, non-controlling interests' share, and the change in equity since `before` (the year or the
    quarter before) that profit, shares issued or bought back and dividends paid do not explain."""
    equity, capital, parent = _d(f.get("equity")), _d(f.get("charter_capital")), _parent_equity(f)
    nci = _d(f.get("minority_equity")) if f.get("minority_equity") is not None else _d(f.get("minority_equity_outside"))
    parts = [_d(f.get(k)) for k in ("npat", "issue_cash", "buyback_cash", "dividends_paid")]
    previous = _d((before or {}).get("equity"))
    other = None if equity is None or previous is None or None in parts else equity - previous - sum(parts, Decimal(0))
    return {"nci": nci, "parent_to_capital": _ratio(parent, capital, _Q2) if parent is not None and capital is not None and capital > 0 else None,
            "nci_share": _ratio(nci, equity) if nci is not None and equity is not None and equity > 0 else None, "equity_other": other}


def _margin_of(flows: dict) -> Decimal | None:
    revenue, gross = flows.get("revenue"), flows.get("gross_profit")
    return None if revenue is None or gross is None or revenue <= 0 else gross / revenue


def _margin_gap(now: dict, before: list[dict]) -> str | None:
    """The period's gross margin against the average of the four periods a year apart before it (points); none without all four."""
    margin, earlier = _margin_of(now), [_margin_of(b) for b in before]
    if margin is None or len(earlier) < 4 or None in earlier:
        return None
    return str((margin - sum(earlier) / 4).quantize(_Q4, ROUND_HALF_UP))


def _deductions(f: dict) -> str | None:
    gross_revenue, deductions = _d(f.get("gross_revenue")), _d(f.get("deductions"))
    return _ratio(deductions, gross_revenue) if gross_revenue is not None and deductions is not None and gross_revenue > 0 else None


def _financial(f: dict) -> dict:
    """The period's financial income less financial costs, the costs beyond interest (shown negative, as the other costs), and the interest
    and dividends received in cash against financial income (which also holds exchange gains and gains on disposals, cashed elsewhere);
    and the period's other income against its own profit before tax (Thu nhập khác bất thường lớn, 14/12/2026), blank without a profit."""
    income, expense, interest, received = (_d(f.get(k)) for k in ("fin_income", "fin_expense", "interest", "interest_received"))
    other, pbt = _d(f.get("other_income")), _d(f.get("pbt"))
    return {"net_financial": _sum(income, -expense if expense is not None else None),
            "fin_expense_other": None if expense is None or interest is None else interest - expense,
            "fin_cash_share": _ratio(received, income) if received is not None and income is not None and income > 0 else None,
            "other_income_share": _ratio(other, pbt) if other is not None and pbt is not None and pbt > 0 else None}


def _tax(f: dict, flows: dict) -> dict:
    """The effective rate on `flows` (the period's tax and profit before tax, or four quarters'), and the period's tax paid in cash against its
    tax expense."""
    tax, pbt = flows.get("tax"), flows.get("pbt")
    charge, paid = _d(f.get("tax")), _d(f.get("tax_paid"))
    return {"etr": _ratio(tax, pbt) if tax is not None and pbt is not None and pbt > 0 else None,
            "tax_paid_share": _ratio(abs(paid), charge) if paid is not None and charge is not None and charge > 0 else None}


def _per_share(f: dict, year: bool = False) -> dict:
    """Parent profit of the period over its end's shares (charter capital ÷ 10.000 đ par), and the reported basic EPS against it: lower when
    the bonus and welfare fund is taken off or shares were issued in the period (a weighted average), higher when shares rose after."""
    npat, capital, eps = _d(f.get("npat_parent")), _d(f.get("charter_capital")), _d(f.get("eps"))
    implied = npat / (capital / PAR) if npat is not None and capital is not None and capital > 0 else None
    # the year's parent profit not in basic EPS (owner, 22/12/2026): VNDirect gives the bonus and welfare fund's balance only, so the
    # appropriation and the weighting of shares are shown together, never split
    gap = npat - eps * (capital / PAR) if year and None not in (npat, eps, capital) and capital > 0 else None
    return {"eps_implied": implied, "eps_ratio": _ratio(eps, implied, _Q2) if eps is not None and implied is not None and implied > 0 else None,
            "eps_gap": _money(gap)}


def _profit_parts(f: dict, revenue: Decimal | None) -> dict:
    """Bài Báo cáo kết quả kinh doanh (owner, 22/12/2026): the part of the consolidated profit outside the parent, the deferred tax income in
    it (negative: a deferred charge), the reported EPS on the 10.000 đ par, and net working capital with the revenue it turns."""
    npat, minority, deferred, eps = (_d(f.get(k)) for k in ("npat", "minority_profit", "tax_deferred", "eps"))
    assets, debts = _d(f.get("current_assets")), _d(f.get("current_liabilities"))
    nwc = assets - debts if assets is not None and debts is not None else None
    return {"minority_profit_share": _ratio(minority, npat) if minority is not None and npat is not None and npat > 0 else None,
            "deferred_tax_share": _ratio(-deferred, npat) if deferred is not None and npat is not None and npat > 0 else None,
            "eps_to_par": _ratio(eps, PAR) if eps is not None else None, "nwc": _money(nwc),
            "nwc_turnover": _ratio(revenue, nwc, _Q2) if revenue is not None and nwc is not None and nwc > 0 else None}


# Bài Báo cáo lưu chuyển tiền tệ (owner, 22/12/2026): the signs of the three flows answer whether operations pay for the investing and
# whether outside money fills the gap; a flow of nought counts as +
CASH_PATTERNS = {"+−−": "kinh doanh tạo tiền đủ đầu tư và trả nợ, cổ tức", "+−+": "kinh doanh tạo tiền, đầu tư nhiều hơn nên vay hoặc phát hành thêm",
                 "++−": "kinh doanh tạo tiền, thu hồi đầu tư, trả nợ hoặc cổ tức", "+++": "cả ba dòng đều vào: tích tiền",
                 "−−+": "kinh doanh âm mà vẫn đầu tư, nhờ vay hoặc phát hành", "−++": "kinh doanh âm, bán tài sản và vay để bù",
                 "−+−": "kinh doanh âm, bán tài sản để trả nợ", "−−−": "cả ba dòng đều ra: tiêu tiền có sẵn"}


def cash_pattern(f: dict) -> str | None:
    """The sign pattern with its meaning, or None when a flow is missing (also bao_cao_tai_chinh's mau_dau_dong_tien)."""
    flows = [_d(f.get(k)) for k in ("cfo", "cfi", "cff")]
    if None in flows:
        return None
    signs = "".join("+" if v >= 0 else "−" for v in flows)
    return f"{' '.join(signs)}: {CASH_PATTERNS[signs]}"


def _cash_pattern(f: dict) -> dict:
    return {"cash_pattern": cash_pattern(f)}


def _years_back(period: str, n: int) -> str:
    return f"{int(period[:4]) - n}{period[4:]}"


def _fixed_years(years: dict) -> dict[str, dict]:
    return {y: _fixed(f, {k: _d(f.get(k)) for k in ("capex", "depreciation", "revenue")}, years.get(str(int(y) - 1))) | _prepaid(f, _d(f.get("pbt")))
            | _activity(f, {k: _d(f.get(k)) for k in ("revenue", "cogs")}, years.get(str(int(y) - 1))) | _liquidity(f) | _capital(f, _derived(f).get("ebitda"))
            | _dividends(f, {k: _d(f.get(k)) for k in ("dividends_paid", "npat_parent")})
            | _debt(f, {k: _derived(f).get(k) for k in ("interest", "ebit")}, years.get(str(int(y) - 1)))
            | _equity(f, years.get(str(int(y) - 1)))
            | {"gross_margin_vs_avg": _margin_gap(_derived(f), [_derived(years[b]) for b in (str(int(y) - k) for k in (1, 2, 3, 4)) if b in years]),
               "deductions_share": _deductions(f)} | _financial(f) | _tax(f, {k: _d(f.get(k)) for k in ("tax", "pbt")}) | _per_share(f, year=True)
            | _profit_parts(f, _d(f.get("revenue"))) | _cash_pattern(f) for y, f in years.items()}


def _fixed_quarters(quarters: dict) -> dict[str, dict]:
    return {p: _fixed(f, _four(quarters, p, ("capex", "depreciation", "revenue")), quarters.get(_prior(p))) | _prepaid(f, _four(quarters, p, ("pbt",))["pbt"])
            | _activity(f, _four(quarters, p, ("revenue", "cogs")), quarters.get(_prior(p))) | _liquidity(f) | _capital(f, _four(quarters, p, ("ebitda",))["ebitda"])
            | _dividends(f, _four(quarters, p, ("dividends_paid", "npat_parent")))
            | _debt(f, _four(quarters, p, ("interest", "ebit")), quarters.get(_prior(p)))
            | _equity(f, quarters.get(_previous_quarter(p)))
            | {"gross_margin_vs_avg": _margin_gap(_four(quarters, p, ("revenue", "gross_profit")),
                                                  [_four(quarters, _years_back(p, k), ("revenue", "gross_profit")) for k in (1, 2, 3, 4)]),
               "deductions_share": _deductions(f)} | _financial(f) | _tax(f, _four(quarters, p, ("tax", "pbt"))) | _per_share(f)
            | _profit_parts(f, _four(quarters, p, ("revenue",))["revenue"]) | _cash_pattern(f) for p, f in quarters.items()}


def _factors(f: dict, flows: dict[str, Decimal | None], before: dict | None) -> dict[str, Decimal | None]:
    """The three DuPont factors at a period's end: `flows` the revenue and parent profit of the period (four quarters in the quarterly
    view), `before` the period a year before for the average total assets and parent equity. A factor without a part or a positive
    divisor is None; the margin may be negative."""
    revenue, npat = flows.get("revenue"), flows.get("npat_parent")
    assets, assets_before = _d(f.get("total_assets")), _d((before or {}).get("total_assets"))
    parent, parent_before = _parent_equity(f), _parent_equity(before) if before else None
    avg_assets = None if assets is None or assets_before is None else (assets + assets_before) / 2
    avg_parent = None if parent is None or parent_before is None else (parent + parent_before) / 2
    return {"dupont_margin": npat / revenue if npat is not None and revenue is not None and revenue > 0 else None,
            "asset_turnover": revenue / avg_assets if revenue is not None and avg_assets is not None and avg_assets > 0 else None,
            "equity_multiplier": avg_assets / avg_parent if avg_assets is not None and avg_parent is not None and avg_parent > 0 else None}


def _driver(now: dict, then: dict | None) -> str | None:
    """The factor whose log changed most from `then` (a year before) to `now`: the logs add up to the log of the ROE ratio, so it is the
    largest share of the change. None unless all six factors are there and positive (a loss in either year cannot be split)."""
    pairs = [(k, now.get(k), (then or {}).get(k)) for k in DUPONT_NAMES]
    if any(a is None or b is None or a <= 0 or b <= 0 for _, a, b in pairs):
        return None
    key, a, b = max(pairs, key=lambda x: abs((x[1] / x[2]).ln()))
    return f"{DUPONT_NAMES[key]} {'↑' if a > b else '↓' if a < b else '='}"


def _two_factors(x: dict) -> dict[str, str | None]:
    """ROA = margin × turnover and ROE = ROA × leverage from the unrounded factors, and ROE − ROA; blank without a factor."""
    m, a, e = (x.get(k) for k in DUPONT_NAMES)
    if None in (m, a, e):
        return dict.fromkeys(("dupont_roa", "dupont_roe", "dupont_lift"))
    roa, roe = m * a, m * a * e
    return {k: str(v.quantize(_Q4, ROUND_HALF_UP)) for k, v in (("dupont_roa", roa), ("dupont_roe", roe), ("dupont_lift", roe - roa))}


def _dupont(periods: dict, flows_of, before_of) -> dict[str, dict]:
    """The DuPont lines of every period: `flows_of(p)` its revenue and parent profit, `before_of(p)` the period a year before."""
    raw = {p: _factors(f, flows_of(p), periods.get(before_of(p))) for p, f in periods.items()}
    out = {}
    for p, x in raw.items():
        out[p] = {"dupont_margin": None if x["dupont_margin"] is None else str(x["dupont_margin"].quantize(_Q4, ROUND_HALF_UP)),
                  **{k: None if x[k] is None else str(x[k].quantize(_Q2, ROUND_HALF_UP)) for k in ("asset_turnover", "equity_multiplier")},
                  **_two_factors(x),
                  "dupont_driver": _driver(x, raw.get(before_of(p)))}
    return out


def _focus(now: dict, then: dict) -> str | None:
    """Trọng tâm chiến lược of `now` against `then` (each its revenue and gross profit); None without both, or sales not above zero."""
    r1, g1, r0, g0 = now.get("revenue"), now.get("gross_profit"), then.get("revenue"), then.get("gross_profit")
    if None in (r1, g1, r0, g0) or r1 <= 0 or r0 <= 0:
        return None
    return FOCUS[(r1 / r0 - 1 >= FOCUS_SALES, g1 / r1 - g0 / r0 >= FOCUS_MARGIN)]


def _focus_years(years: dict) -> dict[str, dict]:
    pick = lambda f: {k: _d((f or {}).get(k)) for k in ("revenue", "gross_profit")}  # noqa: E731
    return {y: {"strategy_focus": _focus(pick(f), pick(years.get(str(int(y) - 1))))} for y, f in years.items()}


def _focus_quarters(quarters: dict) -> dict[str, dict]:
    keys = ("revenue", "gross_profit")
    return {p: {"strategy_focus": _focus(_four(quarters, p, keys), _four(quarters, _prior(p), keys))} for p in quarters}


def _dupont_years(years: dict) -> dict[str, dict]:
    return _dupont(years, lambda y: {k: _derived(years[y]).get(k) for k in ("revenue", "npat_parent")}, lambda y: str(int(y) - 1))


def profitability_by_year(years: dict) -> dict[str, dict]:
    """Bộ chỉ số sinh lợi of every year as bao_cao_tai_chinh gives them (owner, 22/12/2026): gross, pre-tax and net margins over net revenue,
    and the gross profit cushion with the 80% mark; blank without a part or a positive divisor."""
    out = {}
    for y, f in years.items():
        d = _derived(f)
        revenue = d.get("revenue")
        cushion = _profit_shares(d, "sga_to_gross")
        out[y] = {"bien_gop": _ratio(d.get("gross_profit"), revenue) if revenue and revenue > 0 else None,
                  "bien_lntt": _profit_shares(d, "pbt_margin"),
                  "bien_rong": _ratio(d.get("npat_parent"), revenue) if revenue and revenue > 0 else None,
                  "dem_lai_gop": cushion, "lai_gop_mong": None if cushion is None else Decimal(cushion) >= THIN_GROSS}
    return out


def dupont_by_year(years: dict) -> dict[str, dict]:
    """The DuPont lines of every year as bao_cao_tai_chinh gives them (bài Phân tích DuPont, owner 22/12/2026)."""
    names = {"dupont_margin": "bien_rong", "asset_turnover": "vong_quay", "equity_multiplier": "don_bay", "dupont_roa": "roa",
             "dupont_roe": "roe", "dupont_lift": "don_bay_them", "dupont_driver": "nhan_to_doi"}
    return {y: {v: x.get(k) for k, v in names.items()} for y, x in _dupont_years(years).items()}


def _dupont_quarters(quarters: dict) -> dict[str, dict]:
    return _dupont(quarters, lambda p: _four(quarters, p, ("revenue", "npat_parent")), _prior)


def _ebit_split(flows: dict[str, Decimal | None]) -> dict[str, str | None]:
    """Phân bổ EBIT (CGBA buổi 1, 14/12/2026): the interest, tax and profit after tax of `flows` (the period's, or four quarters') as shares
    of their sum, EBIT = profit before tax + interest; they add up to one. Blank without a part or a positive EBIT. The profit is parted into
    the cash dividends paid and what is kept (owner, 25/12/2026), blank without the dividend line."""
    interest, tax, npat, pbt, paid = (flows.get(k) for k in _SPLIT_FLOWS)
    ebit = _sum(pbt, interest)
    if ebit is None or ebit <= 0 or tax is None or npat is None:
        return dict.fromkeys(EBIT_SPLIT_KEYS)
    return {"interest_to_ebit": _ratio(interest, ebit), "tax_to_ebit": _ratio(tax, ebit), "npat_to_ebit": _ratio(npat, ebit),
            "dividends_to_ebit": None if paid is None else _ratio(abs(paid), ebit), "kept_to_ebit": None if paid is None else _ratio(npat - abs(paid), ebit)}


_SPLIT_FLOWS = ("interest", "tax", "npat", "pbt", "dividends_paid")


def _split3_years(years: dict) -> dict[str, dict]:
    """The EBIT split of each year added to the two before it; blank when one of the three is not there."""
    out = {}
    for y in years:
        window = [years.get(str(int(y) - k)) or {} for k in range(3)]
        split = _ebit_split({k: _sum(*(_d(f.get(k)) for f in window)) for k in _SPLIT_FLOWS})
        out[y] = {f"{k}3": split[k] for k in ("interest_to_ebit", "tax_to_ebit", "dividends_to_ebit", "kept_to_ebit")}
    return out


def ebit_split_by_year(years: dict) -> dict[str, dict]:
    """EBIT chia cho ai of every year as bao_cao_tai_chinh gives it (owner, 25/12/2026), as in Bảng số tài chính, with three years added up."""
    names = {"lai_vay": "interest_to_ebit", "thue": "tax_to_ebit", "co_tuc": "dividends_to_ebit", "giu_lai": "kept_to_ebit"}
    three, out = _split3_years(years), {}
    for y, f in years.items():
        own = _ebit_split({k: _d(f.get(k)) for k in _SPLIT_FLOWS})
        out[y] = {v: own[k] for v, k in names.items()} | {"ba_nam": {v: three[y][f"{k}3"] for v, k in names.items()}}
    return out


def _cagr(now: dict[str, Decimal | None], then: dict[str, Decimal | None]) -> dict[str, str | None]:
    """Tăng trưởng kép 3 năm (owner, 14/12/2026): (now ÷ three years before)^(1/3) − 1 for revenue and parent profit, beside VNDirect's
    mean of three yearly growths, which a dip year inflates; blank unless both are above zero."""
    out = {}
    for key, base in (("revenue_cagr3", "revenue"), ("npat_parent_cagr3", "npat_parent")):
        a, b = now.get(base), then.get(base)
        out[key] = None if a is None or b is None or a <= 0 or b <= 0 else str(((a / b) ** (Decimal(1) / 3) - 1).quantize(_Q4, ROUND_HALF_UP))
    return out


def _cagr_years(years: dict) -> dict[str, dict]:
    pick = lambda f: {k: _derived(f).get(k) for k in ("revenue", "npat_parent")}  # noqa: E731
    return {y: _cagr(pick(f), pick(years.get(str(int(y) - 3), {}))) for y, f in years.items()}


def _cagr_quarters(quarters: dict) -> dict[str, dict]:
    keys = ("revenue", "npat_parent")
    return {p: _cagr(_four(quarters, p, keys), _four(quarters, _years_back(p, 3), keys)) for p in quarters}


def z_zone(key: str, score: Decimal) -> str:
    """The lesson's zone of a score: under a cut-off falls in its zone; a cut-off marked True includes itself (2,6 is still grey)."""
    for cut, zone, *inclusive in Z_ZONES[key]:
        if score < cut or (inclusive and score == cut):
            return zone
    return SAFE


def z_scores(f: dict, flows: dict[str, Decimal | None], cap: Decimal | None) -> dict[str, Decimal | None]:
    """Altman 4 biến, Altman 5 biến and Taffler at a period's end: `f` its balance sheet, `flows` the revenue, profit before tax and
    interest of the period (four quarters in the quarterly view), `cap` its market value. A score without a part, or with total assets,
    total liabilities or current liabilities not positive, is None; Altman needs the market value and retained earnings, Taffler neither."""
    g = {k: _d(f.get(k)) for k in ("current_assets", "total_assets", "current_liabilities", "liabilities", "retained")}
    revenue, pbt, interest = (flows.get(k) for k in Z_FLOWS)
    ca, ta, cl, tl, retained = g["current_assets"], g["total_assets"], g["current_liabilities"], g["liabilities"], g["retained"]
    out: dict[str, Decimal | None] = dict.fromkeys(("z_altman4", "z_altman5", "z_taffler"))
    if None in (ca, ta, cl, tl, revenue, pbt) or ta <= 0 or tl <= 0 or cl <= 0:
        return out
    out["z_taffler"] = sum((w * x for w, x in zip(TAFFLER, (pbt / cl, ca / tl, cl / ta, revenue / ta))), Decimal(0))
    if retained is None or interest is None or cap is None:
        return out
    parts = _altman_ratios(g, pbt + interest, cap)
    out["z_altman4"] = sum(altman4_terms(g, pbt + interest, cap), Decimal(0))
    out["z_altman5"] = sum((w * x for w, x in zip(ALTMAN5, (*parts, revenue / ta))), Decimal(0))
    return out


def _altman_ratios(g: dict[str, Decimal], ebit: Decimal, cap: Decimal) -> tuple[Decimal, ...]:
    ta = g["total_assets"]
    return (g["current_assets"] - g["current_liabilities"]) / ta, g["retained"] / ta, ebit / ta, cap / g["liabilities"]


def altman4_terms(g: dict[str, Decimal], ebit: Decimal, cap: Decimal) -> tuple[Decimal, ...]:
    """The four weighted terms of Altman 4 biến (working capital, retained earnings, EBIT, market value over liabilities); they add up to
    the score. `g` holds current assets, total assets, current liabilities, liabilities and retained earnings, all present and the
    divisors positive."""
    return tuple(w * x for w, x in zip(ALTMAN4, _altman_ratios(g, ebit, cap)))


def _z_lines(f: dict, flows: dict[str, Decimal | None], cap: Decimal | None) -> dict[str, str | None]:
    out = {}
    for key, score in z_scores(f, flows, cap).items():
        out[key] = None if score is None else str(score.quantize(_Q2, ROUND_HALF_UP))
        out[f"{key}_zone"] = None if score is None else z_zone(key, score)
    return out


def _z_years(years: dict, year_end_close: dict) -> dict[str, dict]:
    return {y: _z_lines(f, {k: _derived(f).get(k) for k in Z_FLOWS}, cap_at(f, _d((year_end_close.get(y) or {}).get("close"))))
            for y, f in years.items()}


def _z_quarters(quarters: dict, quarter_end_close: dict) -> dict[str, dict]:
    return {p: _z_lines(f, _four(quarters, p, Z_FLOWS), cap_at(f, _d((quarter_end_close.get(p) or {}).get("close")))) for p, f in quarters.items()}


def _merge(*parts: dict[str, dict]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for part in parts:
        for p, v in part.items():
            out.setdefault(p, {}).update(v)
    return out


def _valuation(years: dict, year_end_close: dict) -> dict[str, dict]:
    out = {}
    for y, f in years.items():
        d = _derived(f)
        out[y] = _block(f, _d((year_end_close.get(y) or {}).get("close")), {k: d.get(k) for k in FLOWS},
                        _parent_equity(years.get(str(int(y) - 1), {})))
    return out


def _quarter_valuation(quarters: dict, quarter_end_close: dict) -> dict[str, dict]:
    """Each quarter at its last session's close, its multiples and ROE on the four quarters to it (none when one is missing)."""
    out = {}
    for p, f in quarters.items():
        out[p] = _block(f, _d((quarter_end_close.get(p) or {}).get("close")), _four(quarters, p, FLOWS), _parent_equity(quarters.get(_prior(p), {})))
    return out


FIN_FLOWS = ("npat_parent", "ppop", "operating_income", "operating_revenue", "net_premium", "ins_result", "fin_profit", "pbt",
             "fvtpl_reval_net", "afs_oci")


def _reconciles(f: dict) -> bool:
    """An insurer's parts add up to its profit before tax (true of the layout from mid-2014, not of the one before)."""
    pbt, parts = _d(f.get("pbt")), [_d(f.get(k)) or Decimal(0) for k in INS_PARTS]
    return pbt is not None and f.get("ins_result") is not None and not _off(sum(parts, Decimal(0)), pbt, max(abs(pbt), Decimal(10**9)))


def _insurer(periods: dict) -> dict:
    """The periods with the insurance result kept only where the parts add up."""
    return {p: (f if _reconciles(f) else {k: v for k, v in f.items() if k != "ins_result"}) for p, f in periods.items()}


def _fin_block(f: dict, close: Decimal | None, flows: dict[str, Decimal | None], parent_before: Decimal | None) -> dict:
    """A bank's or securities firm's block at a period's end: its close × its shares and equity, with the profit of `flows`."""
    capital = _d(f.get("charter_capital"))
    shares = capital / PAR if capital is not None and capital > 0 else None
    cap = close * 1000 * shares if close is not None and shares is not None else None
    parent, equity, npat = _parent_equity(f), _d(f.get("equity")), flows.get("npat_parent")
    debt = _sum(_d(f.get("st_debt")), _d(f.get("lt_debt")))
    loans = _d(f.get("loans_gross"))
    return {"market_cap": cap, "parent_equity": parent,
            "bvps": None if parent is None or shares is None else _money(parent / shares),
            "pb": _ratio(cap, parent, _Q2, positive=True), "pe": _ratio(cap, npat, _Q2, positive=True),
            "roe": _ratio(npat, (parent + parent_before) / 2)
            if npat is not None and parent is not None and parent_before is not None and parent + parent_before > 0 else None,
            "p_ppop": _ratio(cap, flows.get("ppop"), _Q2, positive=True), "p_toi": _ratio(cap, flows.get("operating_income"), _Q2, positive=True),
            "debt_to_equity": _ratio(debt, equity, _Q2) if equity is not None and equity > 0 else None,
            "p_revenue": _ratio(cap, flows.get("operating_revenue"), _Q2, positive=True),
            "p_premium": _ratio(cap, flows.get("net_premium"), _Q2, positive=True),
            "investments_to_equity": _ratio(_sum(_d(f.get("cash")), _d(f.get("st_investments")), _d(f.get("lt_investments"))), equity, _Q2)
            if equity is not None and equity > 0 else None,
            "ins_result": flows.get("ins_result"), "fin_profit": flows.get("fin_profit"),
            "fvtpl_reval_net": flows.get("fvtpl_reval_net"), "afs_oci": flows.get("afs_oci"),
            "fvtpl_reval_share": _ratio(flows.get("fvtpl_reval_net"), flows.get("pbt")) if (flows.get("pbt") or 0) > 0 else None,
            **{k: _d(f.get(k)) for k in OFF_BALANCE_KEYS},
            "contingent_to_loans": _ratio(_d(f.get("offbal_contingent")), loans) if loans is not None and loans > 0 else None,
            "credit_to_loans": _ratio(_d(f.get("offbal_credit")), loans) if loans is not None and loans > 0 else None}


def _four(quarters: dict, p: str, keys) -> dict[str, Decimal | None]:
    """Each of `keys` added over the four quarters to p; none when one of them is missing."""
    window = [p]
    while len(window) < 4:
        window.append(_previous_quarter(window[-1]))
    figures = [_derived(quarters[w]) if w in quarters else {} for w in window]
    return {k: _sum(*(x.get(k) for x in figures)) for k in keys}


def _fin_part(periods: dict, blocks: dict[str, dict], spec, four: bool = False) -> dict:
    keys = sorted(periods)
    rows = []
    for item in spec:
        if item[0] == "g":
            rows.append({"key": None, "label": item[1], "kind": "group", "indent": 0, "values": []})
            continue
        key, label, kind, indent = item
        values = [blocks[p].get(key) for p in keys]
        rows.append({"key": key, "label": f"{label} (4 quý)" if four and key in FIN_FLOW_ROWS else label, "kind": kind, "indent": indent,
                     "values": [_money(v) if isinstance(v, Decimal) else v for v in values]})
    return {"periods": keys, "rows": rows}


def _fin_table(record: dict, kind: str, vnstock: dict | None) -> dict:
    raw_q, raw_y = record.get("quarters", {}), record.get("years", {})
    quarters, years = (_insurer(raw_q), _insurer(raw_y)) if kind == "insurance" else (raw_q, raw_y)
    qclose, yclose = record.get("quarter_end_close", {}), record.get("year_end_close", {})
    q = {p: _fin_block(f, _d((qclose.get(p) or {}).get("close")), _four(quarters, p, FIN_FLOWS), _parent_equity(quarters.get(_prior(p), {})))
         for p, f in quarters.items()}
    y = {p: _fin_block(f, _d((yclose.get(p) or {}).get("close")), {k: _derived(f).get(k) for k in FIN_FLOWS},
                       _parent_equity(years.get(str(int(p) - 1), {}))) for p, f in years.items()}
    return {"symbol": record.get("symbol"), "source": record.get("source"), "fetched_at": record.get("fetched_at"),
            "quarters": _fin_part(quarters, q, FIN_SCALE[kind], four=True), "years": _fin_part(years, y, FIN_SCALE[kind]), "summary": None,
            "checks": sorted(_checks(quarters, years, vnstock) + (_ins_checks(raw_q) + _ins_checks(raw_y) if kind == "insurance" else []),
                             key=lambda c: (c["period"], c["check"])),
            "conflicts": record.get("quarters_conflicts", []) + record.get("years_conflicts", [])}


def _ins_checks(periods: dict) -> list[dict]:
    out = []
    for p, f in periods.items():
        pbt = _d(f.get("pbt"))
        if f.get("ins_result") is not None and pbt is not None and not _reconciles(f):
            out.append({"period": p, "check": "ins_reconcile", "label": "Kết quả kinh doanh bảo hiểm để trống: các phần không cộng ra LNTT (mẫu báo cáo cũ)",
                        "a": _money(sum((_d(f.get(k)) or Decimal(0) for k in INS_PARTS), Decimal(0))), "b": _money(pbt)})
    return out


CAP_GAP = Decimal("0.10")
FIXED_LINES_SINCE = 14  # the statements' LINES_VERSION that brought the fixed-asset (8), prepaid-expense (9), goodwill (10), borrowing (11), equity (12), tax (13) and convertible (14) lines


def _invested(f: dict) -> Decimal | None:
    """Equity with minority interests + borrowings - cash and short-term investments, at a period's end."""
    d, parent = _derived(f), _parent_equity(f)
    debt, cash_like = _sum(d.get("st_debt"), d.get("lt_debt")), _sum(d.get("cash"), d.get("st_investments"))
    return None if parent is None or debt is None or cash_like is None else parent + _minority(f) + debt - cash_like


def _roic(figures: list[dict], now: Decimal | None, before: Decimal | None) -> str | None:
    """Core profit of four quarters after their effective tax, over the average invested capital; financial income and one-offs are out."""
    core, pbt, tax = (_sum(*(f.get(k) for f in figures)) for k in ("core_profit", "pbt", "tax"))
    if core is None or pbt is None or tax is None or pbt <= 0 or now is None or before is None or now + before <= 0:
        return None
    rate = tax / pbt
    return None if not 0 <= rate <= 1 else _ratio(core * (1 - rate), (now + before) / 2)  # the same limits as FCFF's tax rate


def _market_value_now(record: dict, closes, check: dict | None = None) -> tuple[Decimal | None, str | None, bool]:
    """Today's market value, the quarter it starts from, and whether VNDirect's share count was used. It starts from that quarter's
    unadjusted close × its shares (charter capital ÷ par), moved by the adjusted series since that session, so a bonus issue or split
    after the quarter does not change it; shares derived from profit and EPS are not used. Shares issued after the quarter that the
    adjusted series does not show leave it short: more than a tenth from VNDirect's value, the latest close × VNDirect's current shares
    is used instead. None without that session in the series."""
    quarters, qclose = record.get("quarters", {}), record.get("quarter_end_close", {})
    based = [p for p in sorted(quarters) if p in qclose and _d(quarters[p].get("charter_capital"))]
    if not closes or not based:
        return None, None, False
    last = based[-1]
    then = next((Decimal(str(v)) for t, v in closes if t.date().isoformat() == qclose[last].get("date")), None)
    close = _d(qclose[last].get("close"))
    if not then or close is None:
        return None, None, False
    latest = Decimal(str(closes[-1][1]))
    cap = close * 1000 * _d(quarters[last]["charter_capital"]) / PAR * latest / then
    theirs, shares = _d((check or {}).get("market_cap")), _d((check or {}).get("shares"))
    if theirs and shares and shares > 0 and abs(cap / theirs - 1) > CAP_GAP:
        return latest * 1000 * shares, last, True
    return cap, last, False


def _summary(record: dict, closes, check: dict | None = None) -> dict | None:
    quarters = record.get("quarters", {})
    have = [p for p in sorted(quarters) if _d(quarters[p].get("npat_parent")) is not None]
    if not have:
        return None
    last = have[-1]
    window = [last]
    while len(window) < 4:
        window.append(_previous_quarter(window[-1]))
    figures = [_derived(quarters[p]) if p in quarters else {} for p in window]
    npat = _sum(*(f.get("npat_parent") for f in figures))
    ebitda = _sum(*(f.get("ebitda") for f in figures))
    latest = quarters[last]
    d = _derived(latest)
    cap, _, replaced = _market_value_now(record, closes, check)
    debt, cash_like = _sum(d.get("st_debt"), d.get("lt_debt")), _sum(d.get("cash"), d.get("st_investments"))
    ev = None if cap is None or debt is None or cash_like is None else cap + debt - cash_like + _minority(latest)
    parent, before = _parent_equity(latest), _parent_equity(quarters.get(_prior(last), {}))
    return {"period": last, "close_date": closes[-1][0].date().isoformat() if closes else None, "market_cap": _money(cap), "npat_ttm": _money(npat),
            "ebitda_ttm": _money(ebitda), "ev": _money(ev), "pe": _ratio(cap, npat, _Q2, positive=True), "pb": _ratio(cap, parent, _Q2, positive=True),
            "ev_ebitda": _ratio(ev, ebitda, _Q2, positive=True),
            "roe": _ratio(npat, (parent + before) / 2) if npat is not None and parent is not None and before is not None and parent + before > 0 else None,
            "shares_from_vndirect": replaced, "roic": _roic(figures, _invested(latest), _invested(quarters[_prior(last)]) if _prior(last) in quarters else None),
            "quarters": list(reversed(window))}


def _previous_quarter(period: str) -> str:
    y, q = int(period[:4]), int(period[-1])
    return f"{y}-Q{q - 1}" if q > 1 else f"{y - 1}-Q4"


def _off(a: Decimal, b: Decimal, scale: Decimal) -> bool:
    return scale != 0 and abs(a - b) > TOLERANCE * abs(scale)


def _checks(quarters: dict, years: dict, vnstock: dict | None) -> list[dict]:
    out = []
    for periods in (quarters, years):
        for p, f in periods.items():
            rev, cogs, gp = _d(f.get("revenue")), _d(f.get("cogs")), _d(f.get("gross_profit"))
            if None not in (rev, cogs, gp) and _off(gp, rev - cogs, rev):
                out.append({"period": p, "check": "gross_profit", "label": "Lợi nhuận gộp ≠ doanh thu thuần − giá vốn", "a": _money(gp), "b": _money(rev - cogs)})
            for net_key, gross_key, dep_key, label in FIXED_BALANCES:
                net, gross, dep = (_d(f.get(k)) for k in (net_key, gross_key, dep_key))
                if None not in (net, gross, dep) and _off(net, gross + dep, gross):
                    out.append({"period": p, "check": net_key, "label": f"{label}: giá trị còn lại ≠ nguyên giá + hao mòn lũy kế",
                                "a": _money(net), "b": _money(gross + dep)})
    for periods in (quarters, years):  # Báo cáo lưu chuyển tiền tệ (owner, 22/12/2026): the cash the flows move ends where the balance sheet does
        for p, f in periods.items():
            begin, net, fx, end = (_d(f.get(k)) for k in ("cash_begin", "net_cash_flow", "cash_fx", "cash_end"))
            if None not in (begin, net, end) and _off(begin + net + (fx or Decimal(0)), end, max(abs(end), abs(begin), Decimal(1))):
                out.append({"period": p, "check": "cash_end", "label": "Tiền đầu kỳ + lưu chuyển thuần + ảnh hưởng tỷ giá ≠ tiền cuối kỳ",
                            "a": _money(begin + net + (fx or Decimal(0))), "b": _money(end)})
    for y, f in years.items():
        for key, label in SUMMED:
            parts = [_d(quarters.get(f"{y}-Q{k}", {}).get(key)) for k in (1, 2, 3, 4)]
            whole = _d(f.get(key))
            if whole is not None and None not in parts and _off(sum(parts), whole, whole):
                out.append({"period": y, "check": key, "label": f"{label}: tổng 4 quý ≠ cả năm", "a": _money(sum(parts)), "b": _money(whole)})
    for p, f in (vnstock or {}).items():
        a, b = _d(quarters.get(p, {}).get("npat_parent")), _d(f.get("npat"))
        if a is not None and b is not None and _off(a, b, b):
            out.append({"period": p, "check": "vnstock_npat", "label": "LNST công ty mẹ: VNDirect ≠ Vnstock", "a": _money(a), "b": _money(b)})
    return sorted(out, key=lambda c: (c["period"], c["check"]))


def _current(record: dict, closes, check: dict | None = None) -> dict:
    """P/E and P/B at the latest close, on the quarter its market value starts from. Blank as _market_value_now is."""
    quarters = record.get("quarters", {})
    close_date = closes[-1][0].date().isoformat() if closes else None
    cap, last, replaced = _market_value_now(record, closes, check)
    if cap is None:
        return {"pe": None, "pb": None, "market_cap": None, "close_date": close_date, "shares_from_vndirect": False}
    npat = _four(quarters, last, ("npat_parent",))["npat_parent"]
    return {"pe": _ratio(cap, npat, _Q2, positive=True), "pb": _ratio(cap, _parent_equity(quarters[last]), _Q2, positive=True), "market_cap": _money(cap), "close_date": close_date,
            "shares_from_vndirect": replaced}


def _ttm_parent(quarters: dict) -> dict[str, str]:
    """Parent profit of the four quarters to each of the latest quarters, where all four are there."""
    out = {}
    for p in sorted(quarters)[-4:]:
        total = _four(quarters, p, ("npat_parent",))["npat_parent"]
        if total is not None:
            out[p] = _money(total)
    return out


# Bẫy P/E (owner's request after the Q3/2026 review): P/E reads high when profit has fallen, low when it has jumped. The application's own lines.
PE_DROP, PE_SPIKE = Decimal("-0.40"), Decimal("0.60")


def _year_before(period: str) -> str:
    year, n = period.split("-Q")
    return f"{int(year) - 1}-Q{n}"


def pe_context(quarters: dict) -> dict | None:
    """Parent profit of the latest four quarters against the four to the same quarter a year before: kind "earnings_drop" (fell 40% or more:
    P/E high because profit fell, not because the price is dear), "earnings_spike" (rose 60% or more: a low P/E may not last), "loss" (P/E means
    nothing), or None. None overall when either window is incomplete; never filled in."""
    latest = next((p for p in sorted(quarters, reverse=True) if _four(quarters, p, ("npat_parent",))["npat_parent"] is not None), None)
    if latest is None:
        return None
    now = _four(quarters, latest, ("npat_parent",))["npat_parent"]
    before = _four(quarters, _year_before(latest), ("npat_parent",))["npat_parent"]
    if before is None:
        return None
    change = now / before - 1 if before > 0 else None
    kind = "loss" if now <= 0 else "earnings_drop" if change is not None and change <= PE_DROP else "earnings_spike" if change is not None and change >= PE_SPIKE else None
    return {"quarter": latest, "year_ago": _year_before(latest), "ttm": _money(now), "ttm_year_ago": _money(before),
            "change": str(change.quantize(_Q4, ROUND_HALF_UP)) if change is not None else None, "kind": kind}


def _with_leases(part: dict, years: dict, leases: dict[str, str]) -> None:
    """Vay nếu tính cả tiền thuê (owner, 29/11/2026): under "Vay / vốn chủ", the minimum lease payments the owner entered in Sổ cam kết
    (tỷ đồng, undiscounted) and borrowings with them over equity, IFRS 16 read roughly; only for the years entered."""
    i = next((k for k, r in enumerate(part["rows"]) if r["key"] == "debt_to_equity"), None)
    if i is None or not leases:
        return
    pay, ratio = [], []
    for p in part["periods"]:
        lease = Decimal(leases[p]) * 1_000_000_000 if leases.get(p) else None
        f = years.get(p, {})
        debt, equity = _sum(_d(f.get("st_debt")), _d(f.get("lt_debt"))), _d(f.get("equity"))
        pay.append(_money(lease) if lease is not None else None)
        ratio.append(_ratio(debt + lease, equity, _Q2) if lease is not None and debt is not None and equity is not None and equity > 0 else None)
    part["rows"][i + 1:i + 1] = [
        {"key": "lease_pay", "label": "Tiền thuê phải trả (sổ cam kết, chưa chiết khấu)", "kind": "money", "indent": 1, "values": pay},
        {"key": "lease_debt_to_equity", "label": "Vay + tiền thuê phải trả / vốn chủ (chưa chiết khấu)", "kind": "x", "indent": 1, "values": ratio}]


def _pct(v: Decimal, sign: bool = True) -> str:
    text = f"{abs(v) * 100:.1f}".replace(".", ",")
    return (("+" if v >= 0 else "−") if sign else "") + text + ("%" if sign else "")


def _growth(now: Decimal | None, before: Decimal | None) -> Decimal | None:
    return None if now is None or before is None or before <= 0 else ((now - before) / before).quantize(_Q4, ROUND_HALF_UP)


def growth_chain(years: dict, eps_basis: dict[str, dict]) -> dict[str, dict]:
    """Chuỗi tăng trưởng (bài Chỉ số sinh lợi HPG, owner 22/12/2026), each year with a year before it: revenue and parent profit growth,
    EPS growth on the company's own share basis (market/audit_opinions), profit growth less EPS growth in points, marked from 10 points
    (profit not reaching each share), and the reading in words; blank without a part or a positive year before."""
    out = {}
    for y in sorted(years):
        before = years.get(str(int(y) - 1))
        if before is None:
            continue
        d, b = _derived(years[y]), _derived(before)
        rev, npat = _growth(d.get("revenue"), b.get("revenue")), _growth(d.get("npat_parent"), b.get("npat_parent"))
        basis = eps_basis.get(y) or {}
        eps = None if basis.get("growth") is None else Decimal(basis["growth"])
        lag = None if npat is None or eps is None else npat - eps
        words = []
        if rev is not None and npat is not None:
            words.append(f"Doanh thu {_pct(rev)} → LNST công ty mẹ {_pct(npat)}" + (f" → EPS {_pct(eps)}" if eps is not None else ""))
            words.append(": biên ròng mở rộng" if npat > rev else ": biên ròng thu hẹp" if npat < rev else ": biên ròng giữ nguyên")
        if lag is not None:
            words.append(f"; EPS chậm hơn LNST {_pct(lag, False)} điểm %, lợi nhuận không về tới từng cổ phiếu (phát hành thêm, ESOP, chuyển đổi)"
                         if lag >= EPS_LAG else f"; EPS tăng nhanh hơn LNST {_pct(-lag, False)} điểm % (mua lại cổ phiếu, số cổ phiếu bình quân giảm, hoặc trích quỹ khen thưởng phúc lợi ít đi)"
                         if lag <= -EPS_LAG else f"; EPS theo kịp LNST (chậm hơn {_pct(lag, False)} điểm %)" if lag >= 0
                         else f"; EPS theo kịp LNST (nhanh hơn {_pct(-lag, False)} điểm %)")
        elif words:
            words.append(f"; chưa có EPS cùng cơ sở ({basis.get('missing') or EPS_UNREAD})")
        out[y] = {"doanh_thu": None if rev is None else str(rev), "lnst_cong_ty_me": None if npat is None else str(npat),
                  "eps_cung_co_so": None if eps is None else str(eps.quantize(_Q4)), "lnst_hon_eps": None if lag is None else str(lag),
                  "khong_ve_co_phieu": None if lag is None else lag >= EPS_LAG, "eps_thieu": None if eps is not None else basis.get("missing") or EPS_UNREAD,
                  "doc": "".join(words) or None}
    return out


def _chain_rows(years: dict, eps_basis: dict[str, dict]) -> dict[str, dict]:
    """The chain's rows of Bảng số tài chính: the points, and the reading in short."""
    rows = {}
    for y, c in growth_chain(years, eps_basis).items():
        rev, npat, lag = (None if c[k] is None else Decimal(c[k]) for k in ("doanh_thu", "lnst_cong_ty_me", "lnst_hon_eps"))
        short = [] if rev is None or npat is None else ["biên ròng mở rộng" if npat > rev else "biên ròng thu hẹp" if npat < rev else "biên ròng giữ nguyên"]
        if lag is not None:
            short.append("EPS chậm hơn" if lag >= EPS_LAG else "EPS nhanh hơn" if lag <= -EPS_LAG else "EPS theo kịp")
        rows[y] = {"eps_lag": c["lnst_hon_eps"], "growth_chain": " · ".join(short) or None}
    return rows


EPS_UNREAD = "Chưa đọc trang báo cáo kết quả kinh doanh đã kiểm toán của năm này"


def _eps_notes(part: dict, basis: dict[str, dict]) -> None:
    """Why a year has no EPS growth on its own basis, beside the blank cell; nothing is filled in from VNDirect's EPS of each year."""
    row = next((r for r in part["rows"] if r["key"] == "eps_same_growth"), None)
    if row is not None:
        row["notes"] = [None if v is not None else (basis.get(p) or {}).get("missing") or EPS_UNREAD for p, v in zip(part["periods"], row["values"])]


# Chế độ Năm tài chính (owner, 23/12/2026): a company whose own year ends elsewhere than 31/12 (SBT 30/06) gets its years from the four
# quarters of each: income and cash-flow lines added up, balance-sheet lines and cash at the end the last quarter's, cash at the start the
# first's; EPS left out (quarterly EPS of different share counts do not add up). Keyed by the year it ends in; only whole years.
_FIRST_QUARTER = frozenset({"cash_begin"})
_LAST_QUARTER = frozenset({"cash_end"})


def fiscal_quarters(periods: dict, end: dict) -> dict:
    """Quarter-keyed values renamed to the company's own year: with the year ending 30/06, Q3/2024 is "2025-Q1" and Q2/2025 "2025-Q4"."""
    k = end["thang"] // 3
    out = {}
    for p, v in periods.items():
        y, j = int(p[:4]), int(p[-1])
        out[f"{y if j <= k else y + 1}-Q{(j - k - 1) % 4 + 1}"] = v
    return dict(sorted(out.items()))


def calendar_quarter(fy: int, n: int, end: dict) -> tuple[int, int]:
    """The calendar (year, quarter) of quarter n of the company's year fy."""
    k = end["thang"] // 3
    j = (n + k - 1) % 4 + 1
    return (fy if j <= k else fy - 1), j


def year_figures(quarters: dict) -> dict[str, dict[str, str]]:
    """Whole years of quarter-keyed figures (Q1–Q4 of each year present): flows added up, balances and cash at the end the Q4 figure,
    cash at the start the Q1 figure; EPS left out."""
    from investment_agent.market.statements import _BALANCE_LINES
    out = {}
    for y in sorted({int(p[:4]) for p in quarters}):
        keys = [f"{y}-Q{j}" for j in (1, 2, 3, 4)]
        if not all(p in quarters for p in keys):
            continue
        parts = [quarters[p] for p in keys]
        figures = {}
        for line in sorted({line for f in parts for line in f} - {"eps"}):
            if line in _BALANCE_LINES or line in _LAST_QUARTER:
                value = parts[-1].get(line)
            elif line in _FIRST_QUARTER:
                value = parts[0].get(line)
            else:
                values = [f.get(line) for f in parts]
                value = None if None in values else _plain_sum(values)
            if value is not None:
                figures[line] = value
        out[str(y)] = figures
    return out


def fiscal_year_figures(quarters: dict, end: dict) -> dict[str, dict[str, str]]:
    if end["thang"] % 3 or (end["ngay"], end["thang"]) == (31, 12):
        return {}
    return year_figures(fiscal_quarters(quarters, end))


def _plain_sum(values: list[str]) -> str:
    return format(sum(Decimal(v) for v in values).normalize(), "f")


def _year_part(years: dict, year_end_close: dict, eps_basis: dict) -> dict:
    return _part(years, sorted(years), extra=_merge(_valuation(years, year_end_close), _fixed_years(years), _dupont_years(years), _focus_years(years),
                                                    {y: _ebit_split({k: _d(f.get(k)) for k in _SPLIT_FLOWS}) for y, f in years.items()},
                                                    _split3_years(years), _net_debt_rows(years), _cagr_years(years), _z_years(years, year_end_close),
                                                    {y: {"eps_same_growth": eps_basis.get(y, {}).get("growth")} for y in years},
                                                    _chain_rows(years, eps_basis)),
                 spec=P_AND_L + FIXED + PREPAID + LIQUIDITY + WORKING + ACTIVITY + DEBT + CAPITAL + NET_DEBT_CHANGE + EQUITY + DIVIDEND + SPLIT3 + TAX + PER_SHARE + SCALE + DUPONT + Z_SCORE)


def _fiscal_part(record: dict, end: dict | None) -> dict | None:
    if not end or (end["ngay"], end["thang"]) == (31, 12) or end["thang"] % 3:
        return None
    fy = fiscal_year_figures(record.get("quarters", {}), end)
    if not fy:
        return None
    k = end["thang"] // 3
    closes = {y: c for y in fy if (c := (record.get("quarter_end_close") or {}).get(f"{y}-Q{k}"))}
    part = _year_part(fy, closes, {})
    for row in part["rows"]:
        if row["kind"] == "money":
            row["values"] = [_money(v) if isinstance(v, Decimal) else v for v in row["values"]]
    return part


def statement_table(record: dict, *, closes, vnstock: dict | None, kind: str | None = None, check: dict | None = None,
                    leases: dict[str, str] | None = None, eps_basis: dict[str, dict] | None = None, fiscal_note: str | None = None,
                    fiscal_end: dict | None = None) -> dict:
    """fiscal_end: market/audit_opinions.stored_fiscal_year_end of the ticker; ending elsewhere than 31/12, the table adds its own years
    (fiscal_years, Chế độ Năm tài chính, 23/12/2026).
    fiscal_note: market/audit_opinions.fiscal_note of the ticker, said over the years (Ghi chú năm tài chính, 23/12/2026).
    leases: the minimum lease payments by year (tỷ đồng) from the owner's Sổ cam kết, for the yearly "Vay + tiền thuê" lines.
    eps_basis: each year's EPS growth on the company's own share basis, or why not (market/audit_opinions.eps_same_basis)."""
    if kind in FIN_SCALE:
        return {**_fin_table(record, kind, vnstock), "current": _current(record, closes, check), "ttm_parent": _ttm_parent(record.get("quarters", {})),
                "pe_context": pe_context(record.get("quarters", {}))}
    quarters, years = record.get("quarters", {}), record.get("years", {})
    year_part = _year_part(years, record.get("year_end_close", {}), eps_basis or {})
    quarter_part = _part(quarters, sorted(quarters), extra=_merge(_quarter_valuation(quarters, record.get("quarter_end_close", {})),
                                                                  _fixed_quarters(quarters), _dupont_quarters(quarters), _focus_quarters(quarters),
                                                                  {p: _ebit_split(_four(quarters, p, _SPLIT_FLOWS)) for p in quarters},
                                                                  _cagr_quarters(quarters), _z_quarters(quarters, record.get("quarter_end_close", {}))),
                         spec=P_AND_L + FIXED + PREPAID + LIQUIDITY + WORKING + ACTIVITY + DEBT + CAPITAL + EQUITY + DIVIDEND + TAX + PER_SHARE + SCALE + DUPONT + Z_SCORE)
    for row in quarter_part["rows"]:  # these ratios run over the four quarters to each quarter
        if row["key"] in ("capex_to_depreciation", "ppe_turnover", "prepaid_to_pbt", "avg_rate", "icr", "gross_margin_vs_avg", "etr",
                          "dupont_margin", "asset_turnover", "equity_multiplier", "dupont_roa", "dupont_roe", "dupont_lift", "strategy_focus", "nwc_turnover", "net_debt_ebitda", *PAYOUT_KEYS, *ACTIVITY_KEYS, *EBIT_SPLIT_KEYS, *CAGR_KEYS, "z_altman4", "z_altman5", "z_taffler"):
            row["label"] = f"{row['label']} (4 quý)"
    _with_leases(year_part, years, leases or {})
    _eps_notes(year_part, eps_basis or {})
    for row in year_part["rows"] + quarter_part["rows"]:  # money lines of the valuation block arrive as Decimals
        if row["kind"] == "money":
            row["values"] = [_money(v) if isinstance(v, Decimal) else v for v in row["values"]]
    return {"symbol": record.get("symbol"), "source": record.get("source"), "fetched_at": record.get("fetched_at"),
            "quarters": quarter_part, "years": year_part, "summary": _summary(record, closes, check),
            "current": _current(record, closes, check), "ttm_parent": _ttm_parent(quarters), "pe_context": pe_context(quarters),
            "checks": _checks(quarters, years, vnstock), "fiscal_note": fiscal_note,
            "fiscal_years": (fp := _fiscal_part(record, fiscal_end)),
            "fiscal_end": {"ngay": fiscal_end["ngay"], "thang": fiscal_end["thang"]} if fp else None,
            "conflicts": record.get("quarters_conflicts", []) + record.get("years_conflicts", []),
            "checked": record.get("years_checked", []),  # a year's two figures settled by its quarters (Giữ bản khớp số quý, 23/12/2026)
            # a record kept before the fixed-asset lines (version 8) has none yet; periods with a finance lease, which has no line of its own
            "fixed_assets_pending": record.get("lines_version", 1) < FIXED_LINES_SINCE,
            "finance_lease": sorted({p for part in (quarters, years) for p, f in part.items() if (_d(f.get("ppe_lease_net")) or 0) != 0})}


# EV/EBITDA lịch sử (owner, 16/12/2026; CGBA bài 4.1.3, ví dụ 1 "so sánh với chính doanh nghiệp trong quá khứ"): the median EV/EBITDA of
# the twenty quarters before the latest (five years; twelve at least), each at its quarter's close and four quarters of EBITDA, with the
# latest quarter's four-quarter EBITDA, net debt and non-controlling interests, for Định giá tham khảo. Peers have no public EV.
EV_QUARTERS, EV_MIN_QUARTERS = 20, 12


def ev_ebitda_history(record: dict | None) -> dict:
    out = {"median": None, "quarters": 0, "now": None, "quarter": None, "ebitda_ttm": None, "net_debt": None, "minority": None, "reason": None}
    quarters = (record or {}).get("quarters") or {}
    if not quarters:
        return {**out, "reason": "Chưa có báo cáo theo quý"}
    blocks = _quarter_valuation(quarters, (record or {}).get("quarter_end_close") or {})
    keys = sorted(quarters)
    latest = keys[-1]
    past = [Decimal(blocks[k]["ev_ebitda"]) for k in keys[:-1][-EV_QUARTERS:] if blocks[k].get("ev_ebitda") is not None]
    if len(past) < EV_MIN_QUARTERS:
        return {**out, "quarter": latest, "reason": f"Cần EV/EBITDA của ít nhất {EV_MIN_QUARTERS} quý trước quý mới nhất (có {len(past)})"}
    flows, now = _four(quarters, latest, ("ebitda",)), blocks[latest]
    ordered = sorted(past)
    mid = len(ordered) // 2
    median = ordered[mid] if len(ordered) % 2 else (ordered[mid - 1] + ordered[mid]) / 2
    out.update(median=median, quarters=len(past), now=_d(now.get("ev_ebitda")), quarter=latest, ebitda_ttm=flows["ebitda"],
               net_debt=now.get("net_debt"), minority=_minority(quarters[latest]))
    if flows["ebitda"] is None or flows["ebitda"] <= 0:
        return {**out, "reason": "EBITDA 4 quý gần nhất không dương hoặc thiếu"}
    if now.get("net_debt") is None:
        return {**out, "reason": f"Thiếu vay hoặc tiền quý {latest} để tính nợ ròng"}
    return out
