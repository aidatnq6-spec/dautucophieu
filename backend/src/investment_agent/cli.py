"""Small local command surface: source audits and the scheduled after-close run."""

import argparse
import json
import re
from pathlib import Path

from investment_agent.market.coverage import audit_case, audit_universe, load_fixture_cases


FIXTURES = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "market" / "coverage_cases.json"


def _utf8_output(stream) -> None:
    """Write Vietnamese whatever the console code page: run by hand through a pipe, Windows gives cp1252 and printing a sector name
    failed after the work was done (25/11/2026). The scheduler already asks for UTF-8 (jobs.step), so its output does not change."""
    if (getattr(stream, "encoding", None) or "").lower().replace("-", "") != "utf8" and hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")


def main() -> int:
    import sys
    _utf8_output(sys.stdout)
    _utf8_output(sys.stderr)
    parser = argparse.ArgumentParser(prog="investment_agent")
    commands = parser.add_subparsers(dest="command", required=True)
    audit = commands.add_parser("data-audit")
    audit.add_argument("--fixtures", action="store_true", help="use synthetic local cases")
    audit.add_argument("--output-dir", type=Path, default=Path.cwd())
    tick = commands.add_parser("scheduled-run", help="one scheduler wake-up (Windows Task Scheduler)")
    tick.add_argument("--calendar", type=Path, required=True, help="owner-verified trading calendar JSON")
    tick.add_argument("--data-dir", type=Path, required=True)
    backup = commands.add_parser("backup", help="local backup of data/ plus the personal Firestore export")
    backup.add_argument("--data-dir", type=Path, required=True)
    backup.add_argument("--backup-dir", type=Path, required=True)
    backup.add_argument("--kind", choices=["daily", "weekly", "manual", "auto"], default="daily",
                        help="auto: the scheduler's kind, or nothing when no backup is due")
    vaudit = commands.add_parser("vnstock-audit", help="depth check of Vnstock data against the 10-year requirement")
    vaudit.add_argument("--symbols", required=True, help="comma-separated tickers")
    vaudit.add_argument("--output-dir", type=Path, required=True)
    groups = commands.add_parser("index-groups", help="save current index constituents (e.g. VN30, VN100) for the watchlist")
    groups.add_argument("--groups", default="VN30,VN100")
    groups.add_argument("--output", type=Path, required=True)
    sync = commands.add_parser("market-sync", help="load recent Vnstock daily prices (adjusted) into the local store")
    sync.add_argument("--symbols", required=True, help="comma-separated tickers, or @file with one ticker per line")
    sync.add_argument("--data-dir", type=Path, required=True)
    sync.add_argument("--calendar", type=Path, required=True)
    sync.add_argument("--days", type=int, default=30)
    sync.add_argument("--index", action="store_true", help="the symbols are indices (e.g. VNINDEX), quoted in points")
    macro = commands.add_parser("macro-sync", help="fetch automatic macro indicators (FRED, Vietcombank) into data/macro")
    macro.add_argument("--data-dir", type=Path, required=True)
    bs = commands.add_parser("beta-sync", help="beta, market cap, P/E and P/B of every watched ticker and HOSE listed company (VNDirect) into data/beta.json, for the CAPM hint, Beta theo ngành and P/E, P/B cùng ngành")
    bs.add_argument("--data-dir", type=Path, required=True)
    es = commands.add_parser("erp-sync", help="Damodaran's equity risk premium for Vietnam into data/erp.json, at most weekly")
    es.add_argument("--data-dir", type=Path, required=True)
    fn = commands.add_parser("fund-nav-sync", help="NAV/đơn vị of every open-ended fund from Fmarket into data/fund-nav.json, one call")
    fn.add_argument("--data-dir", type=Path, required=True)
    tl = commands.add_parser("thesis-lights", help="after the close, one Telegram note for thesis indicators newly at their bad level and scenario reviews due")
    tl.add_argument("--data-dir", type=Path, required=True)
    ra = commands.add_parser("receivable-alerts", help="one Telegram note when a held ticker shows a receivable sign it did not show before")
    ra.add_argument("--data-dir", type=Path, required=True)
    sa = commands.add_parser("source-alerts", help="one Telegram note when a public source failed three macro runs in a row, and when it is back")
    sa.add_argument("--data-dir", type=Path, required=True)
    sr = commands.add_parser("signal-runs-alerts", help="one Telegram note when a session signal has held several sessions in a row")
    sr.add_argument("--data-dir", type=Path, required=True)
    sg = commands.add_parser("sjc-gap-alerts", help="one Telegram note when SJC's gap to the world gold price crosses the owner's threshold")
    sg.add_argument("--data-dir", type=Path, required=True)
    uc = commands.add_parser("us-calendar", help="read the Fed's and BLS's release calendars once a day and remind the day before")
    uc.add_argument("--data-dir", type=Path, required=True)
    cw = commands.add_parser("calendar-watch", help="from 1 December, one Telegram note when HOSE posts next year's holiday calendar")
    cw.add_argument("--data-dir", type=Path, required=True)
    ma = commands.add_parser("macro-alerts", help="Nhắc vĩ mô: the lights' changes and Nhắc thanh khoản và tỷ giá in one Telegram note")
    ma.add_argument("--data-dir", type=Path, required=True)
    me = commands.add_parser("macro-events-remind", help="one Telegram note the day before the owner's macro events marked for a reminder")
    me.add_argument("--data-dir", type=Path, required=True)
    fh = commands.add_parser("fund-holdings-sync", help="every open-ended fund's published top holdings from Fmarket into data/fund-holdings.json, "
                             "a fund read again only when its month changes")
    fh.add_argument("--data-dir", type=Path, required=True)
    ic = commands.add_parser("index-closes-rebuild", help="rebuild VN-Index and VN30 daily closes in points (VNDirect from 08/2017, CafeF before), "
                             "after a backup into backups/; run once")
    ic.add_argument("--data-dir", type=Path, required=True)
    gp = commands.add_parser("gold-price-sync", help="Phú Quý's and Ngọc Thịnh's gold buying and selling prices per chỉ, one page each")
    gp.add_argument("--data-dir", type=Path, required=True)
    wb = commands.add_parser("weekly-brief", help="Bản tin tuần over Telegram on the weekend, once per week")
    wb.add_argument("--data-dir", type=Path, required=True)
    wb.add_argument("--calendar", type=Path, required=True)
    wb.add_argument("--resend", action="store_true", help="send this week's note again (owner's request), on the weekend only")
    pa = commands.add_parser("price-alerts", help="during the session, Telegram note for the owner's price levels crossed")
    pa.add_argument("--data-dir", type=Path, required=True)
    wn = commands.add_parser("war-news", help="Nhắc chiến sự: Telegram once two papers carry the same Middle East war event; the night is gathered to 06:00")
    wn.add_argument("--data-dir", type=Path, required=True)
    mm = commands.add_parser("market-moves", help="Telegram when Brent moves 5% from the day before or gold 3% in 24 hours; the night is gathered to 06:00")
    mm.add_argument("--data-dir", type=Path, required=True)
    sc = commands.add_parser("screen-check", help="Bộ lọc tín hiệu: Telegram note for tickers new to a saved screen, after the close")
    sc.add_argument("--data-dir", type=Path, required=True)
    sc.add_argument("--calendar", type=Path, required=True)
    tc = commands.add_parser("thesis-check", help="Luận điểm đầu tư: check the owner's conditions and send a Telegram note for those broken")
    tc.add_argument("--data-dir", type=Path, required=True)
    tc.add_argument("--calendar", type=Path, required=True)
    tc.add_argument("--scope", choices=("price", "data"), required=True)
    lc = commands.add_parser("lights-check", help="Telegram when a colour on Bảng đèn chỉ báo sớm changes")
    lc.add_argument("--data-dir", type=Path, required=True)
    hc = commands.add_parser("health-check", help="Telegram once for each new problem with the unattended work, and when it recovers")
    hc.add_argument("--data-dir", type=Path, required=True)
    bd = commands.add_parser("backup-drill", help="restore the newest backup into a temporary folder, once a week")
    bd.add_argument("--data-dir", type=Path, required=True)
    bd.add_argument("--force", action="store_true", help="run now even if the last drill is under a week old")
    qa = commands.add_parser("quarter-alerts", help="Telegram note when a watched ticker's new quarter first appears in the statements")
    qa.add_argument("--data-dir", type=Path, required=True)
    frs = commands.add_parser("financial-ratios-sync", help="quarterly bank, securities and insurance ratios (VNDirect) into data/financial-ratios")
    frs.add_argument("--data-dir", type=Path, required=True)
    bns = commands.add_parser("bank-notes-sync", help="loans by group and deposits by kind of watched banks (Vietcap notes, 10 s apart, weekly) into data/bank-notes")
    bns.add_argument("--data-dir", type=Path, required=True)
    bns.add_argument("--force", action="store_true", help="refresh every watched bank now, however recent its record")
    cns = commands.add_parser("company-notes-sync", help="notes of non-financial HOSE companies, watched first and weekly, the rest every two weeks (Vietcap, 10 s apart, 40 a run) into data/company-notes")
    cns.add_argument("--data-dir", type=Path, required=True)
    ids = commands.add_parser("insider-docs-sync", help="volumes of watched tickers' HOSE insider reports that VNDirect lacks, read on this machine from the attached PDFs and kept only when before ± traded = after (30 a run) into data/insider-docs")
    ids.add_argument("--data-dir", type=Path, required=True)
    ids.add_argument("--limit", type=int, default=30)
    shd = commands.add_parser("share-docs-sync", help="shares outstanding HOSE and VNDirect disagree on: take the count of the source a watched ticker's newest issue report or voting-share notice gives to the share, read on this machine into data/share-docs; counts only")
    shd.add_argument("--data-dir", type=Path, required=True)
    fls = commands.add_parser("filings-sync", help="Văn bản công bố: up to 60 new filings of watched tickers a night within 25 minutes, 40 in a reporting season (statements from the company's shareholder page in data/report-sources.json, resolutions from it and VNDirect), read on this machine into data/filings")
    fls.add_argument("--data-dir", type=Path, required=True)
    fls.add_argument("--limit", type=int, default=60)
    fls.add_argument("--minutes", type=int, help="default: 25, or 40 for an evening in a reporting season")
    fls.add_argument("--catch-up", action="store_true", help="the 08:30 run: only when the last run left files waiting")
    flr = commands.add_parser("filings-reread", help="Văn bản công bố: download again the stored filings with pages read as noise (tables scanned sideways) and read those pages only, turned upright; run by hand, each file once")
    flr.add_argument("--data-dir", type=Path, required=True)
    flr.add_argument("--limit", type=int, default=200)
    ens = commands.add_parser("esop-news-sync", help="Gợi ý đợt ESOP: VNDirect disclosure news of watched tickers of the three latest years whose title names an ESOP issue, into data/esop-news (titles only)")
    ens.add_argument("--data-dir", type=Path, required=True)
    hol = commands.add_parser("holders-sync", help="Đọc cổ đông và giao dịch nội bộ: every watched ticker's major holders and officers (after 30 days) and HOSE trade notices (after a day) from VNDirect, into data/company and data/insider; counts only")
    hol.add_argument("--data-dir", type=Path, required=True)
    aos = commands.add_parser("audit-opinions-sync", help="Ý kiến kiểm toán: the auditor's report pages of watched tickers' audited annual statements of the three latest years and reviewed half-year statements of the two latest (CafeF, the first 20 pages read on this machine), at most 30 files and 20 minutes a night, into data/audit-opinions")
    aos.add_argument("--data-dir", type=Path, required=True)
    stx = commands.add_parser("statement-texts-sync", help="Kho toàn văn BCTC: the latest audited annual statements of watched tickers read whole (OCR on this machine) into data/bctc-text, at most 30 minutes a day")
    stx.add_argument("--data-dir", type=Path, required=True)
    flc = commands.add_parser("filings-check", help="whether robots.txt lets this app read a company's shareholder page, and the statements and resolutions it links to; writes nothing")
    flc.add_argument("--url", required=True)
    vcs = commands.add_parser("valuation-check-sync", help="VNDirect's market value, P/E and P/B of each watched ticker, to compare with Bảng số tài chính")
    vcs.add_argument("--data-dir", type=Path, required=True)
    ivs = commands.add_parser("index-valuation-sync", help="fetch daily P/E and P/B of VNINDEX and VN30 (VNDirect) into data/index-valuation")
    ivs.add_argument("--data-dir", type=Path, required=True)
    gr = commands.add_parser("general-ratios-sync", help="VNDirect's quarterly ratios of HOSE tickers outside banks, securities and insurance into data/financial-ratios-general")
    gr.add_argument("--data-dir", type=Path, required=True)
    gr.add_argument("--limit", type=int, default=60, help="tickers per run: never fetched first, then those older than a week")
    gr.add_argument("--symbols", help="comma-separated tickers to fetch now, however recent")
    phist = commands.add_parser("price-history-sync", help="VNDirect's adjusted daily closes since 2013 of HOSE tickers into data/price-history")
    phist.add_argument("--data-dir", type=Path, required=True)
    phist.add_argument("--limit", type=int, default=60, help="tickers per run: never fetched first, then those older than a week")
    phist.add_argument("--symbols", help="comma-separated tickers to fetch now, however recent")
    crs = commands.add_parser("clear-rules-save", help="Quy tắc rõ mỗi tối: which clearly measured rules each watched ticker matches at the newest session, kept to tell the changes; counts only")
    crs.add_argument("--data-dir", type=Path, required=True)
    ora = commands.add_parser("own-rule-alerts", help="one Telegram note when a held ticker comes to five worse rules of its own after twenty evenings under that")
    ora.add_argument("--data-dir", type=Path, required=True)
    osh = commands.add_parser("oil-shocks-sync", help="Nhóm dầu khí khi dầu biến động mạnh: once a month, Brent from FRED against HOSE's stored closes")
    osh.add_argument("--data-dir", type=Path, required=True)
    rcs = commands.add_parser("rule-checks-sync", help="Kiểm chứng quy tắc kỹ thuật: once a month, VNDirect's candles of VN100 since 2016 and what followed each rule of the course, the results into data/rule-checks.json")
    rcs.add_argument("--data-dir", type=Path, required=True)
    fsync = commands.add_parser("foreign-sync", help="HOSE foreign trading by session (VNDirect) into data/foreign, about a year, for the brief")
    fsync.add_argument("--data-dir", type=Path, required=True)
    fsync.add_argument("--limit", type=int, default=260, help="sessions per run: newest first; a missing one asked again while among the last 20")
    prop = commands.add_parser("proprietary-sync", help="HOSE proprietary trading by session (VNDirect) into data/proprietary, about a year, for tu_doanh")
    prop.add_argument("--data-dir", type=Path, required=True)
    prop.add_argument("--limit", type=int, default=260, help="sessions per run: newest first; a missing one asked again while among the last 20")
    ihsync = commands.add_parser("index-history-sync", help="refresh data/index-history (statements and unadjusted closes) for dinh_gia_lich_su")
    ihsync.add_argument("--data-dir", type=Path, required=True)
    ihsync.add_argument("--limit", type=int, default=60, help="tickers per run: never fetched first, then those older than a week")
    ihist = commands.add_parser("index-history", help="work out VN-Index P/E and P/B before VNDirect's series from today's HOSE tickers (one-off, ~15 min)")
    ihist.add_argument("--data-dir", type=Path, required=True)
    psync = commands.add_parser("plans-sync", help="business plans of watched tickers from CafeF (current year) into data/annual-plans-cafef")
    psync.add_argument("--data-dir", type=Path, required=True)
    ssync = commands.add_parser("statements-sync", help="full statements of watched tickers (VNDirect) for Bảng số tài chính; banks, securities firms and insurers apart")
    ssync.add_argument("--data-dir", type=Path, required=True)
    ssync.add_argument("--limit", type=int, default=8)
    ssync.add_argument("--all", action="store_true", help="every watched ticker, for the first load")
    fsync = commands.add_parser("fundamentals-sync", help="refresh statements for the Định giá page (paced for Vnstock's limit)")
    fsync.add_argument("--data-dir", type=Path, required=True)
    fsync.add_argument("--limit", type=int, default=8)
    fsync.add_argument("--all", action="store_true", help="every watched ticker, for the first load")
    fsync.add_argument("--symbols", help="comma-separated tickers to refresh now, however recent their data")
    trend = commands.add_parser("trend-run", help="build the Xu hướng board after 15:30 on trading days")
    trend.add_argument("--data-dir", type=Path, required=True)
    trend.add_argument("--calendar", type=Path, required=True)
    sectors = commands.add_parser("industries", help="save ICB level-2 sectors of the synced tickers for the market page")
    sectors.add_argument("--symbols", required=True, help="comma-separated tickers, or @file with one ticker per line")
    sectors.add_argument("--output", type=Path, required=True)
    wealth = commands.add_parser("wealth-alerts", help="Việc tài chính hôm nay: the personal reminders of this run in one Telegram note")
    wealth.add_argument("--data-dir", type=Path, required=True)
    folio = commands.add_parser("portfolio-alerts", help="Danh mục hôm nay: buy plan, insider notices, drawdowns and theses in one Telegram note")
    folio.add_argument("--data-dir", type=Path, required=True)
    folio.add_argument("--calendar", type=Path, required=True)
    fc = commands.add_parser("forecast-alerts", help="Sổ dự báo: one Telegram note when a forecast is settled right or wrong")
    fc.add_argument("--data-dir", type=Path, required=True)
    journal = commands.add_parser("journal-review", help="Nhật ký: Telegram reminder when a price moved another threshold step")
    journal.add_argument("--data-dir", type=Path, required=True)
    events = commands.add_parser("events-sync", help="corporate events of watched tickers; Telegram reminder 5 days ahead")
    events.add_argument("--data-dir", type=Path, required=True)
    brief = commands.add_parser("brief-snapshot", help="public market snapshot of the latest session for the after-close brief")
    brief.add_argument("--data-dir", type=Path, required=True)
    brief.add_argument("--calendar", type=Path, required=True)
    ins = commands.add_parser("insights-run", help="read new public ACBS/World Bank reports with AI (public text only), then Telegram")
    ins.add_argument("--data-dir", type=Path, required=True)
    ins.add_argument("--calendar", type=Path, required=True)
    ins.add_argument("--min-hours", type=float, default=6, help="skip when the previous run is more recent than this")
    args = parser.parse_args()
    if args.command == "vnstock-audit":
        return vnstock_audit(_symbols(args.symbols), args.output_dir)
    if args.command == "index-groups":
        from investment_agent.market.providers.hose_baskets import latest_size_baskets
        try:
            telegram = _scheduled_telegram(args.output.parent)
        except Exception:  # personal settings not loaded: the groups are still refreshed, the note waits in the file
            telegram = None
        return index_groups([g.strip().upper() for g in args.groups.split(",") if g.strip()], args.output, hose=latest_size_baskets,
                            send=telegram[0] if telegram else None)
    if args.command == "market-sync":
        return market_sync(_symbols(args.symbols), args.data_dir, args.calendar, args.days, index=args.index)
    if args.command == "foreign-sync":
        return foreign_sync(args.data_dir, limit=args.limit)
    if args.command == "proprietary-sync":
        return proprietary_sync(args.data_dir, limit=args.limit)
    if args.command == "index-history-sync":
        return index_history_sync(args.data_dir, limit=args.limit)
    if args.command == "index-history":
        return index_history_cli(args.data_dir)
    if args.command == "plans-sync":
        return plans_sync(args.data_dir)
    if args.command == "statements-sync":
        return statements_sync(args.data_dir, limit=None if args.all else args.limit)
    if args.command == "fundamentals-sync":
        return fundamentals_sync(args.data_dir, limit=None if args.all or args.symbols else args.limit,
                                 symbols=_symbols(args.symbols) if args.symbols else None)
    if args.command == "trend-run":
        return trend_run(args.data_dir, args.calendar)
    if args.command == "macro-sync":
        return macro_sync(args.data_dir)
    if args.command == "index-valuation-sync":
        return index_valuation_sync(args.data_dir)
    if args.command == "general-ratios-sync":
        return general_ratios_sync(args.data_dir, limit=args.limit, symbols=args.symbols.split(",") if args.symbols else None)
    if args.command == "price-history-sync":
        return price_history_sync(args.data_dir, limit=args.limit, symbols=args.symbols.split(",") if args.symbols else None)
    if args.command == "clear-rules-save":
        return clear_rules_save(args.data_dir)
    if args.command == "own-rule-alerts":
        return own_rule_alerts_cli(args.data_dir)
    if args.command == "oil-shocks-sync":
        return oil_shocks_sync(args.data_dir)
    if args.command == "rule-checks-sync":
        return rule_checks_sync(args.data_dir)
    if args.command == "beta-sync":
        return beta_sync(args.data_dir)
    if args.command == "erp-sync":
        return erp_sync_cli(args.data_dir)
    if args.command == "fund-nav-sync":
        return fund_nav_sync_cli(args.data_dir)
    if args.command == "thesis-lights":
        return thesis_lights_cli(args.data_dir)
    if args.command == "receivable-alerts":
        return receivable_alerts_cli(args.data_dir)
    if args.command == "source-alerts":
        return source_alerts_cli(args.data_dir)
    if args.command == "signal-runs-alerts":
        return signal_runs_alerts_cli(args.data_dir)
    if args.command == "sjc-gap-alerts":
        return sjc_gap_alerts_cli(args.data_dir)
    if args.command == "us-calendar":
        return us_calendar_cli(args.data_dir)
    if args.command == "calendar-watch":
        return calendar_watch_cli(args.data_dir)
    if args.command == "macro-alerts":
        return macro_alerts_cli(args.data_dir)
    if args.command == "macro-events-remind":
        return macro_events_cli(args.data_dir)
    if args.command == "fund-holdings-sync":
        return fund_holdings_sync_cli(args.data_dir)
    if args.command == "gold-price-sync":
        return gold_price_sync_cli(args.data_dir)
    if args.command == "index-closes-rebuild":
        return index_closes_cli(args.data_dir)
    if args.command == "lights-check":
        return lights_check_cli(args.data_dir)
    if args.command == "health-check":
        return health_check_cli(args.data_dir)
    if args.command == "backup-drill":
        return backup_drill_cli(args.data_dir, force=args.force)
    if args.command == "quarter-alerts":
        return quarter_alerts_cli(args.data_dir)
    if args.command == "weekly-brief":
        return weekly_brief_cli(args.data_dir, args.calendar, resend=args.resend)
    if args.command == "price-alerts":
        return price_alerts_cli(args.data_dir)
    if args.command == "war-news":
        return war_news_cli(args.data_dir)
    if args.command == "market-moves":
        return market_moves_cli(args.data_dir)
    if args.command == "screen-check":
        return screen_check_cli(args.data_dir, args.calendar)
    if args.command == "thesis-check":
        return thesis_check_cli(args.data_dir, args.calendar, args.scope)
    if args.command == "financial-ratios-sync":
        return financial_ratios_sync(args.data_dir)
    if args.command == "valuation-check-sync":
        return valuation_check_sync(args.data_dir)
    if args.command == "bank-notes-sync":
        return bank_notes_sync(args.data_dir, force=args.force)
    if args.command == "company-notes-sync":
        return company_notes_sync(args.data_dir)
    if args.command == "insider-docs-sync":
        return insider_docs_sync(args.data_dir, limit=args.limit)
    if args.command == "share-docs-sync":
        return share_docs_sync(args.data_dir)
    if args.command == "filings-sync":
        return filings_sync(args.data_dir, limit=args.limit, minutes=args.minutes, catch_up=args.catch_up, held=_held_tickers)
    if args.command == "audit-opinions-sync":
        return audit_opinions_sync(args.data_dir, held=_held_tickers)
    if args.command == "statement-texts-sync":
        return statement_texts_sync(args.data_dir, held=_held_tickers)
    if args.command == "esop-news-sync":
        return esop_news_sync(args.data_dir)
    if args.command == "holders-sync":
        return holders_sync(args.data_dir)
    if args.command == "filings-reread":
        return filings_reread(args.data_dir, limit=args.limit)
    if args.command == "filings-check":
        return filings_check(args.url)
    if args.command == "industries":
        return industries(_symbols(args.symbols), args.output)
    if args.command == "backup":
        return run_backup(args.data_dir, args.backup_dir, args.kind)
    if args.command == "scheduled-run":
        return scheduled_run(args.calendar, args.data_dir)
    if args.command == "wealth-alerts":
        return wealth_alerts_cli(args.data_dir)
    if args.command == "portfolio-alerts":
        return portfolio_alerts_cli(args.data_dir, args.calendar)
    if args.command == "forecast-alerts":
        return forecast_alerts_cli(args.data_dir)
    if args.command == "journal-review":
        return journal_cli(args.data_dir)
    if args.command == "events-sync":
        return events_cli(args.data_dir)
    if args.command == "brief-snapshot":
        return brief_snapshot_cli(args.data_dir, args.calendar)
    if args.command == "insights-run":
        return insights_cli(args.data_dir, args.calendar, min_hours=args.min_hours)
    if not args.fixtures:
        parser.error("data-audit currently requires --fixtures; live provider audits are not configured")
    reports = [audit_case(case) for case in load_fixture_cases(FIXTURES)]
    aggregate = audit_universe(reports)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    json_path = args.output_dir / "data-audit.json"
    md_path = args.output_dir / "data-audit.md"
    json_path.write_text(json.dumps({"aggregate": aggregate.to_dict(), "issuers": [r.to_dict() for r in reports]}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text("# Synthetic market data audit\n\n" + aggregate.to_markdown() + "\n\n" + "\n\n".join(r.to_markdown() for r in reports) + "\n", encoding="utf-8")
    print(json_path)
    print(md_path)
    return 0


def _not_configured(exc: Exception) -> dict:
    """A step that cannot start; a missing calendar also says which year and what to do, for logs/scheduler.log (owner, 23/11/2026)."""
    return {"status": "not_configured", "reason": type(exc).__name__, **({"message": str(exc)} if isinstance(exc, CalendarMissing) else {})}


from investment_agent.market.calendar import CalendarMissing, _read_calendar, load_calendar  # noqa: E402,F401 (moved 28/11/2026)


def _symbols(raw: str) -> list[str]:
    text = Path(raw[1:]).read_text(encoding="utf-8") if raw.startswith("@") else raw.replace(",", "\n")
    return [s.strip().upper() for s in text.splitlines() if s.strip() and not s.strip().startswith("#")]


def vnstock_audit(symbols: list[str], output_dir: Path, provider=None, today=None) -> int:
    from datetime import date
    from investment_agent.market.providers.vnstock_adapter import ProviderUnavailable, VnstockProvider, audit_symbol
    provider = provider or VnstockProvider()
    today = today or date.today()
    results = []
    for symbol in symbols:
        try:
            results.append(audit_symbol(provider, symbol, today=today))
        except ProviderUnavailable as exc:
            print(json.dumps({"status": "not_configured", "reason": str(exc)}, ensure_ascii=False))
            return 2
        except Exception as exc:  # one failing symbol is recorded, the audit continues
            results.append({"symbol": symbol, "error": type(exc).__name__})
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "vnstock-audit.json").write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    passed = sum(1 for r in results if r.get("meets_10y_prices") and r.get("meets_40_quarters"))
    print(json.dumps({"status": "ok", "symbols": len(results), "meet_10y_and_40q": passed, "file": str(output_dir / "vnstock-audit.json")}))
    return 0


def _read_json(path: Path) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _basket_note(changes: dict, hose_info: dict | None) -> str:
    when = (f" (thông báo HOSE kỳ {hose_info['period']}, hiệu lực {hose_info['effective'].strftime('%d/%m/%Y')})"
            if hose_info else " (theo VNDirect)")
    lines = [f"Rổ chỉ số HOSE thay đổi{when}:"]
    for g, (added, removed) in changes.items():
        parts = ([f"thêm {', '.join(added)}"] if added else []) + ([f"bớt {', '.join(removed)}"] if removed else [])
        lines.append(f"- {g}: {'; '.join(parts)}")
    return "\n".join(lines + ["Danh sách theo dõi đã cập nhật nhóm chỉ số."])


def _asia(data_dir: Path, now, get) -> dict:
    from zoneinfo import ZoneInfo

    from investment_agent.market.asia_indices import read_asia
    return read_asia(data_dir, get=get, now=now.astimezone(ZoneInfo("Asia/Ho_Chi_Minh")))


def _us(data_dir: Path, now) -> dict:
    """Chứng khoán Mỹ for the snapshot: the closes macro-sync stored from FRED (nothing is fetched here)."""
    from zoneinfo import ZoneInfo

    from investment_agent.market.leading import MacroStore
    from investment_agent.market.us_indices import us_indices
    return us_indices(MacroStore(data_dir), today=now.astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).date())


def _vn30_weights(data_dir: Path, session) -> dict:
    """VN30's weight inputs from HOSE's notice (index-groups.json), when the notice is in effect on the session."""
    kept = _read_json(data_dir / "index-groups.json").get("vn30_weights") or {}
    return (kept.get("members") or {}) if kept.get("effective") and kept["effective"] <= session.isoformat() else {}


def _vd_shares(symbols: list[str], get) -> dict:
    from investment_agent.market.providers.vndirect_data import outstanding_shares
    return outstanding_shares(symbols, get=get)


def index_groups(groups: list[str], output: Path, provider=None, today=None, get=None, hose=None, send=None) -> int:
    """VN30 from VNDirect (its listing marks VN30 members only). VN100 from HOSE's size-index notice (hose: market.providers.hose_baskets)
    from the day it takes effect; until then, or when the notice cannot be read whole, the saved members are kept with the day they were
    taken ("kept"), never worked out. A change of members is told once over Telegram (send), kept to retry when it did not go out."""
    from datetime import date
    if provider is None:
        from investment_agent.market.providers import vndirect_data as vd
        today = today or date.today()
        saved = _read_json(output)
        members, kept = {}, {}
        sources = dict(saved.get("group_sources") or {})
        for g in groups:
            fresh = vd.index_members(g, get=get or vd.default_get)
            if fresh:
                members[g] = fresh
                sources.pop(g, None)
            elif g in saved.get("groups", {}):
                members[g] = saved["groups"][g]
                if g not in sources:  # a list read from HOSE stays HOSE's, dated by its notice
                    kept[g] = (saved.get("kept") or {}).get(g) or saved.get("as_of")
        payload = {"as_of": today.isoformat(), "source": "vndirect:finfo", "groups": members, "kept": kept}
        hose_info, hose_status = None, None
        if hose is not None and "VN100" in groups:
            try:
                hose_info = hose()
                hose_status = {"status": "ok", "notice_id": hose_info["notice_id"], "effective": hose_info["effective"].isoformat()}
            except Exception as exc:  # the source down or the notice not whole: the saved list stays, the reason is said
                hose_status = {"status": "error", "reason": str(exc)[:200]}
        if hose_info is not None:
            vn100 = sorted(hose_info["groups"]["VN100"])
            if hose_info["effective"] <= today:
                members["VN100"] = vn100
                kept.pop("VN100", None)
                sources["VN100"] = {"source": "hose", "notice_id": hose_info["notice_id"], "period": hose_info["period"],
                                    "effective": hose_info["effective"].isoformat()}
                if (hose_info["groups"].get("weights") or {}).get("VN30"):  # for Tín hiệu phiên: mã kéo VN30
                    payload["vn30_weights"] = {"effective": hose_info["effective"].isoformat(), "notice_id": hose_info["notice_id"],
                                               "period": hose_info["period"], "members": hose_info["groups"]["weights"]["VN30"]}
                if "VN30" in members and sorted(hose_info["groups"]["VN30"]) != sorted(members["VN30"]):
                    payload["vn30_check"] = {"hose": sorted(hose_info["groups"]["VN30"]), "vndirect": sorted(members["VN30"]),
                                             "notice_id": hose_info["notice_id"]}
            elif sorted(members.get("VN100") or []) != vn100:
                payload["pending"] = {"VN100": {"effective": hose_info["effective"].isoformat(), "notice_id": hose_info["notice_id"],
                                                "members": vn100}}
        if sources:
            payload["group_sources"] = sources
        if "vn30_weights" not in payload and saved.get("vn30_weights"):
            payload["vn30_weights"] = saved["vn30_weights"]
        # VN30 changing is HOSE's review of its baskets.
        before = saved.get("groups", {}).get("VN30")
        if "VN30" in members and before is not None and sorted(before) != sorted(members["VN30"]):
            payload["vn30_changed_on"] = today.isoformat()
        elif saved.get("vn30_changed_on"):
            payload["vn30_changed_on"] = saved["vn30_changed_on"]
        changes = {}
        for g in ("VN30", "VN100"):
            old, new = set(saved.get("groups", {}).get(g) or []), set(members.get(g) or [])
            if old and new and old != new:
                changes[g] = (sorted(new - old), sorted(old - new))
        notes = [n for n in (saved.get("note_pending"), _basket_note(changes, hose_info if "VN100" in changes else None) if changes else None) if n]
        sent = 0
        for note in notes:
            if send is not None and send(note):
                sent += 1
            else:
                payload["note_pending"] = note if "note_pending" not in payload else payload["note_pending"] + "\n\n" + note
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        out = {"status": "ok", "groups": {g: len(m) for g, m in members.items()}, "kept": kept, "changes": {g: {"added": a, "removed": r}
                                                                                                          for g, (a, r) in changes.items()}, "sent": sent}
        if hose_status:
            out["hose"] = hose_status
        print(json.dumps(out, ensure_ascii=False))
        return 0
    from investment_agent.market.providers.vnstock_adapter import SOURCE, ProviderUnavailable
    try:
        members = {g: provider.index_members(g) for g in groups}
    except ProviderUnavailable as exc:
        print(json.dumps({"status": "not_configured", "reason": str(exc)}, ensure_ascii=False))
        return 2
    output.parent.mkdir(parents=True, exist_ok=True)
    payload = {"as_of": (today or date.today()).isoformat(), "source": f"vnstock:{SOURCE}", "groups": members}
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"status": "ok", "groups": {g: len(m) for g, m in members.items()}}))
    return 0


def _same_bar(a, b) -> bool:
    return a.model_dump(exclude={"observed_at"}) == b.model_dump(exclude={"observed_at"})


# Months with quarterly or annual report deadlines: 17 tickers older than 3 days a night covers the 50 watched in 3 days.
REPORTING_MONTHS = (1, 2, 4, 5, 7, 8, 10, 11)


def index_history_cli(data_dir: Path, *, get=None, now=None, sleep=None) -> int:
    """Fetch what is missing, work the series out, compare it with VNDirect month by month and keep the days before VNDirect's first."""
    import time
    from datetime import datetime, timezone
    from investment_agent.market.hose_joined import read_joined, since_joined
    from investment_agent.market.index_history import IndexHistoryStore, build_history, compare, compute_index, top_members
    from investment_agent.market.series import SeriesStore
    if get is None:
        import httpx

        def get(url):
            response = httpx.get(url, timeout=60, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.text
    symbols = json.loads((data_dir / "hose-listing.json").read_text(encoding="utf-8"))["listing"]["symbols"]
    store = IndexHistoryStore(data_dir / "index-history")
    built = build_history(store, symbols, get=get, now=now or datetime.now(timezone.utc), sleep=sleep or time.sleep)
    joined = read_joined(data_dir)
    records = {s: {**rec, "closes": since_joined(rec.get("closes", []), joined.get(s))} for s in symbols if (rec := store.read(s))}
    multiples = SeriesStore(data_dir / "index-valuation")
    checks = {}
    # VN-Index: every ticker; VN30: an estimated basket, the thirty largest by capitalisation each half-year.
    for index, basket, members in (("VNINDEX", "all", None), ("VN30", "top30", top_members(records, size=30))):
        calc = compute_index(records, members=members)
        vnd = {k: multiples.read(f"{index}-{k}-1d") for k in ("pe", "pb")}
        first = min((p[0][0].date() for p in vnd.values() if p), default=None)
        check = {**compare(calc, vnd), "tickers": len(records), "basket": basket, "vndirect_from": first.isoformat() if first else None}
        for k in ("pe", "pb"):
            multiples.upsert(f"{index}-{k}-calc-1d", [(datetime.combine(d, datetime.min.time()), format(v[k], "f")) for d, v in sorted(calc.items())
                                                     if first is None or d < first])
        (data_dir / "index-valuation" / f"{index}-calc-check.json").write_text(json.dumps(check, ensure_ascii=False), encoding="utf-8")
        checks[index] = check
    failed = {k: v for k, v in built.items() if v != "ok"}
    print(json.dumps({"status": "ok" if not failed else "partial", "built": built, "compare": checks["VNINDEX"], "vn30": checks["VN30"]},
                     ensure_ascii=False))
    return 0 if not failed else 1


def foreign_sync(data_dir: Path, *, limit: int = 260, get=None, now=None, sleep=None) -> int:
    """Khối ngoại theo phiên (market.foreign_history) into data/foreign, kept as proprietary-sync keeps tự doanh."""
    from investment_agent.market.foreign_history import sync_foreign
    return proprietary_sync(data_dir, limit=limit, get=get, now=now, sleep=sleep, sync=sync_foreign)


def proprietary_sync(data_dir: Path, *, limit: int = 260, get=None, now=None, sleep=None, sync=None) -> int:
    """Exit 0 when every session asked came back (with figures or posted as missing), 1 when some failed (each is reported).
    sync: the store's sync function (tự doanh by default; foreign_sync passes khối ngoại's)."""
    import time
    from datetime import datetime, timedelta, timezone
    from zoneinfo import ZoneInfo
    from investment_agent.market.proprietary_history import KEEP_DAYS, sync_proprietary
    sync_proprietary = sync or sync_proprietary
    from investment_agent.public_tools import _sessions
    if get is None:
        import httpx

        def get(url):
            response = httpx.get(url, timeout=60, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.text
    now = now or datetime.now(timezone.utc)
    today = now.astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).date()
    sessions, _ = _sessions(today - timedelta(days=KEEP_DAYS), today, Path(data_dir))
    out = sync_proprietary(Path(data_dir), get=get, now=now, sessions=sorted(sessions), limit=limit, sleep=sleep or time.sleep)
    print(json.dumps(out))
    return 0 if out["status"] == "ok" else 1


def index_history_sync(data_dir: Path, *, limit: int = 60, get=None, now=None, sleep=None) -> int:
    """Exit 0 when every ticker due this run came back, 1 when some failed (each is reported, its stored record kept)."""
    import time
    from datetime import datetime, timezone
    from investment_agent.market.index_history import IndexHistoryStore, refresh_history
    if get is None:
        import httpx

        def get(url):
            response = httpx.get(url, timeout=60, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.text
    symbols = json.loads((data_dir / "hose-listing.json").read_text(encoding="utf-8"))["listing"]["symbols"]
    out = refresh_history(IndexHistoryStore(data_dir / "index-history"), symbols, get=get, now=now or datetime.now(timezone.utc), limit=limit,
                          sleep=sleep or time.sleep)
    print(json.dumps(out))
    return 0 if out["status"] == "ok" else 1


def plans_sync(data_dir: Path, *, get=None, now=None, sleep=None) -> int:
    """Exit 0 unless a ticker failed to load; a ticker whose plan has no figures (banks write theirs in words) is not a failure."""
    import time
    from datetime import datetime, timezone
    from investment_agent.market.plans_cafef import PlanStore, sync_plans
    from investment_agent.market.watchlist import load_watchlist
    if get is None:
        import httpx

        def get(url):
            response = httpx.get(url, timeout=30, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.text
    results = sync_plans(PlanStore(data_dir / "annual-plans-cafef"), list(load_watchlist(data_dir).symbols), get=get,
                         now=now or datetime.now(timezone.utc), sleep=sleep or time.sleep)
    failed = {k: v for k, v in results.items() if v.startswith("error:")}
    print(json.dumps({"status": "ok" if not failed else "partial", "results": results}, ensure_ascii=False))
    return 0 if not failed else 1


def statements_sync(data_dir: Path, *, limit: int | None, get=None, now=None, sleep=None) -> int:
    """Exit 0 when every ticker due was refreshed, 1 when some failed (each is reported)."""
    import time
    from datetime import datetime, timezone
    from zoneinfo import ZoneInfo
    from investment_agent.market.reporting_season import season_quarter
    from investment_agent.market.sectors import load_sectors
    from investment_agent.market.statements import StatementStore, sync_statements
    from investment_agent.market.watchlist import load_watchlist
    if get is None:
        import httpx

        def get(url):
            response = httpx.get(url, timeout=60, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.text
    sectors = load_sectors(data_dir)[0]
    watched = {s: sectors.get(s) for s in load_watchlist(data_dir).symbols}
    now = now or datetime.now(timezone.utc)
    awaited = season_quarter(now.astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).date())  # Tiến độ mùa báo cáo (owner, 27/12/2026)
    results = sync_statements(StatementStore(data_dir / "statements"), watched, get=get, now=now, limit=limit, sleep=sleep or time.sleep, wait_for=awaited)
    results |= sync_statements(StatementStore(data_dir / "statements-financial"), watched, get=get, now=now, limit=limit, sleep=sleep or time.sleep,
                               kinds=("bank", "securities", "insurance"), wait_for=awaited)  # their own layouts, apart from the statements other features read
    failed = {k: v for k, v in results.items() if v != "ok"}
    print(json.dumps({"status": "ok" if not failed else "partial", "results": results}, ensure_ascii=False))
    return 0 if not failed else 1


def fundamentals_sync(data_dir: Path, *, limit: int | None, symbols: list[str] | None = None, provider=None, now=None, sleep=None) -> int:
    import time
    from datetime import datetime, timezone
    from zoneinfo import ZoneInfo
    from investment_agent.market.fundamentals import FundamentalsStore, sync_fundamentals
    from investment_agent.market.fundamentals_vndirect import VndirectFundamentals
    from investment_agent.market.providers.vnstock_adapter import VnstockProvider
    from investment_agent.market.reporting_season import has_quarter, season_quarter, year_cash_to_build
    from investment_agent.market.series import SeriesStore
    from investment_agent.market.statements import StatementStore
    from investment_agent.market.watchlist import load_watchlist
    now = now or datetime.now(timezone.utc)
    # Named tickers are refreshed now (max age 0); otherwise the stalest watched tickers, more often in the months reports are due.
    max_age, limit = (0, limit) if symbols else (3, max(limit or 0, 17)) if now.month in REPORTING_MONTHS else (7, limit)
    store, watched = FundamentalsStore(data_dir / "fundamentals"), list(load_watchlist(data_dir).symbols)
    awaited, first = season_quarter(now.astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).date()), []
    if awaited and not symbols:  # its quarter was stored just above but not built yet: tonight, not in three days (owner, 27/12/2026)
        kept = [StatementStore(data_dir / folder) for folder in ("statements", "statements-financial")]

        def newer(s: str) -> bool:  # a new quarter, or the year's cash flow that came after it (owner, 28/12/2026)
            built, stored = store.read(s) or {}, [k.read(s) for k in kept]
            return any(has_quarter(r, awaited) for r in stored) and ((built.get("latest_quarter_seen") or {}).get("quarter") or "") < awaited \
                or year_cash_to_build(stored[0], built, awaited)
        first = [s for s in watched if newer(s)]
    out = sync_fundamentals(store, SeriesStore(data_dir / "trend-sources"), symbols or watched, first=first, provider=provider or VndirectFundamentals(data_dir, prices=VnstockProvider()),
                            now=now, limit=limit, max_age_days=max_age, sleep=sleep or time.sleep)
    print(json.dumps(out, ensure_ascii=False))
    return 1 if out["errors"] else 0


def trend_run(data_dir: Path, calendar_path: Path, now=None, provider=None, get=None) -> int:
    """Exit 0 when the board was built or the run was skipped, 1 when a source failed (the board is still saved)."""
    from datetime import datetime, timezone
    from investment_agent.market.providers.vnstock_adapter import VnstockProvider
    from investment_agent.market.trend import run_trend
    if get is None:
        import httpx

        def get(url):
            response = httpx.get(url, timeout=30, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.text
        from investment_agent.market.fred import with_fred
        get = with_fred(get)
    result = run_trend(data_dir, load_calendar(calendar_path), now=now or datetime.now(timezone.utc), provider=provider or VnstockProvider(),
                       get=get)
    print(json.dumps(result, ensure_ascii=False))
    return 1 if result.get("errors") else 0


MACRO_TIMEOUTS = ("error:ReadTimeout", "error:ConnectTimeout", "error:WriteTimeout", "error:PoolTimeout")
# also asked again after the pause: a host that could not be reached at all (nso.gov.vn's name servers fail for up to a minute)
MACRO_ASK_AGAIN = (*MACRO_TIMEOUTS, "error:ConnectError", "error:ServerError")  # and a server's 429 or 5xx (sbv.gov.vn, 11/2026)
OMO_MAX_AGE_DAYS = 7  # the OMO page shows one session; a missed run is late, not stale, while a session this recent is stored
MACRO_SLOW_PAUSE = 30  # seconds before asking a slow source again
MACRO_SLOW_TIMEOUT = 90


def macro_sync(data_dir: Path, get=None, slow_get=None, sleep=None, get_bytes=None, indicators=None, extras: bool = True) -> int:
    """Every source's result is reported. Indicators whose source timed out are asked once more after a pause, with a longer wait
    (stockbiz is often slow), and so are those whose host could not be reached or answered a server error.

    Exit 1 only when something is stale (owner, 21/11/2026): a failed indicator with no figure inside its own age, a failed OMO read
    with no session in 7 days, or any other failed source. A failure whose series still stands for today is "late": reported, exit 0.
    indicators / extras=False: one indicator alone, without the other sources (tests)."""
    import time
    from datetime import datetime, timezone
    from investment_agent.market.leading import MacroStore, fetch_auto, load_indicators

    def fetcher(timeout):
        import httpx

        def fetch(url):
            response = httpx.get(url, timeout=timeout, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.text
        return fetch
    def bytes_fetcher(timeout):
        import httpx

        def fetch(url):
            response = httpx.get(url, timeout=timeout, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.content
        return fetch
    if get_bytes is None and get is None:  # injected text fetchers (tests) get no live workbook download
        get_bytes = bytes_fetcher(60)
    from investment_agent.market.fred import with_fred
    get, slow_get = get or with_fred(fetcher(30)), slow_get or with_fred(fetcher(MACRO_SLOW_TIMEOUT))
    sleep = sleep or time.sleep
    indicators = load_indicators() if indicators is None else indicators
    results = fetch_auto(indicators, MacroStore(data_dir), get=get, sleep=sleep)
    if extras:
        before = set(results)
        _macro_extras(data_dir, results, get=get, get_bytes=get_bytes, sleep=sleep)
        # the series read beside the indicators (commodities, US indices, chain series) keep their status too, for danh_sach_vi_mo
        MacroStore(data_dir).record_statuses({k: v for k, v in results.items() if k not in before and k not in ("omo", "fiscal", "policy_rates", "quarterly", "bop", "central_baseline")})
    slow =[i for i in indicators if results.get(i["id"]) in MACRO_ASK_AGAIN]
    if slow or {results.get(k) for k in ("omo", "fiscal", "policy_rates", "quarterly", "bop")} & set(MACRO_ASK_AGAIN):
        sleep(MACRO_SLOW_PAUSE)
    if slow:
        results.update(fetch_auto(slow, MacroStore(data_dir), get=slow_get, sleep=sleep))
    if results.get("omo") in MACRO_ASK_AGAIN:
        from investment_agent.market.omo import OmoStore, omo_sync
        results["omo"] = omo_sync(OmoStore(data_dir), get=slow_get)
    if results.get("fiscal") in MACRO_ASK_AGAIN:
        from investment_agent.market.fiscal import FiscalStore, fiscal_sync
        from investment_agent.market.leading import VN
        results["fiscal"] = fiscal_sync(FiscalStore(data_dir), get=slow_get, today=datetime.now(VN).date())
    if results.get("quarterly") in MACRO_ASK_AGAIN:
        from investment_agent.market.leading import VN
        from investment_agent.market.quarterly import QuarterStore, quarterly_sync
        results["quarterly"] = quarterly_sync(QuarterStore(data_dir), get=slow_get, today=datetime.now(VN).date())
    if results.get("policy_rates") in MACRO_ASK_AGAIN:
        from investment_agent.market.leading import VN
        from investment_agent.market.policy_rates import PolicyRateStore, policy_rates_sync
        results["policy_rates"] = policy_rates_sync(PolicyRateStore(data_dir), get=slow_get, today=datetime.now(VN).date())
    if results.get("bop") in MACRO_ASK_AGAIN:
        from investment_agent.market.balance_of_payments import BopStore, bop_sync
        from investment_agent.market.leading import VN
        results["bop"] = bop_sync(BopStore(data_dir), get=slow_get, today=datetime.now(VN).date())
    failed = {k: v for k, v in results.items() if v not in ("ok", "manual")}  # a hand-entered indicator has nothing to fetch
    late, stale = _macro_late(data_dir, failed, indicators)
    # every source of this run, for Nhắc lỗi nguồn (source-alerts counts runs in a row)
    last = Path(data_dir) / "macro" / "_last_run.json"
    last.parent.mkdir(parents=True, exist_ok=True)
    last.write_text(json.dumps({"at": datetime.now(timezone.utc).isoformat(), "results": results}), encoding="utf-8")
    print(json.dumps({"status": "ok" if not failed else "partial", "late": late, "stale": stale, "results": results}))
    return 1 if stale else 0


def _macro_late(data_dir: Path, failed: dict, indicators: list[dict]) -> tuple[list[str], list[str]]:
    """(late, stale) among the failed sources: late while the stored series still stands for today."""
    from datetime import date, datetime
    from investment_agent.market.leading import VN, MacroStore
    from investment_agent.market.omo import OmoStore
    from investment_agent.market.us_indices import INDICES as US_INDICES, MAX_AGE_DAYS as US_MAX_AGE
    today, store = datetime.now(VN).date(), MacroStore(data_dir)
    from investment_agent.market.history_series import MAX_AGE_DAYS as HISTORY_MAX_AGE
    from investment_agent.market.leading import CHAIN_SERIES
    from investment_agent.market.value_chains import CHAIN_MAX_AGE_DAYS, COMMODITY_MAX_AGE_DAYS
    chain = {**dict.fromkeys(CHAIN_SERIES, COMMODITY_MAX_AGE_DAYS), **CHAIN_MAX_AGE_DAYS}  # the ages Chuỗi giá trị itself goes by (owner, 02/01/2027)
    limits = {**chain, **{k: US_MAX_AGE for k, _, _ in US_INDICES}, **HISTORY_MAX_AGE, **{i["id"]: i["max_age_days"] for i in indicators}}
    late, stale = [], []
    for key in sorted(failed):
        if key in limits:
            points = store.read(key)
            fresh = bool(points) and (today - date.fromisoformat(points[-1]["date"])).days <= limits[key]
        elif key == "omo":
            sessions = OmoStore(data_dir).sessions()
            fresh = bool(sessions) and (today - date.fromisoformat(sessions[-1]["date"])).days <= OMO_MAX_AGE_DAYS
        elif key == "fiscal":
            from investment_agent.market.fiscal import MAX_AGE_DAYS as FISCAL_MAX_AGE, FiscalStore
            months = FiscalStore(data_dir).months()
            fresh = bool(months) and (today - date.fromisoformat(max(months))).days <= FISCAL_MAX_AGE
        elif key == "policy_rates":
            from investment_agent.market.policy_rates import MAX_AGE_DAYS as RATES_MAX_AGE, PolicyRateStore
            read_on = PolicyRateStore(data_dir).read_on("rates")
            fresh = read_on is not None and (today - read_on).days <= RATES_MAX_AGE
        elif key == "quarterly":
            from investment_agent.market.quarterly import MAX_AGE_DAYS as QUARTER_MAX_AGE, QuarterStore, quarter_end
            quarters = QuarterStore(data_dir).quarters()
            fresh = bool(quarters) and (today - quarter_end(max(quarters))).days <= QUARTER_MAX_AGE
        elif key == "bop":
            from investment_agent.market.balance_of_payments import MAX_AGE_DAYS as BOP_MAX_AGE, BopStore, quarter_end as bop_quarter_end
            stored = BopStore(data_dir).read().get("quarters")
            fresh = bool(stored) and (today - bop_quarter_end(max(stored))).days <= BOP_MAX_AGE
        else:
            fresh = False
        (late if fresh else stale).append(key)
    return late, stale


def _macro_extras(data_dir: Path, results: dict, *, get, get_bytes, sleep) -> None:
    """The sources beyond the indicators: factors, world prices, Chuỗi giá trị series, the yearly central rate and OMO."""
    from investment_agent.market.leading import (MacroStore, fetch_chain_extras, fetch_chain_markets, fetch_chain_series, fetch_commodities,
                                                 fetch_factors)
    results.update(fetch_factors(MacroStore(data_dir), get=get, sleep=sleep))  # long oil and US dollar history for the sensitivity reading
    from investment_agent.market.us_indices import fetch_us_indices
    results.update(fetch_us_indices(MacroStore(data_dir), get=get, sleep=sleep))  # Chứng khoán Mỹ (FRED), beside the Asian indices
    from investment_agent.market.history_series import fetch_history_series
    from investment_agent.market.leading import VN as _VN
    from datetime import datetime as _datetime
    # Lịch sử vĩ mô dài for Thống kê lịch sử (World Bank, FRED), once a week
    results.update(fetch_history_series(MacroStore(data_dir), Path(data_dir), get=get, sleep=sleep, today=_datetime.now(_VN).date()))
    results.update(fetch_commodities(MacroStore(data_dir), get=get, sleep=sleep))  # monthly world prices for Chuỗi giá trị
    results.update(fetch_chain_series(MacroStore(data_dir), get=get, get_bytes=get_bytes, sleep=sleep))  # urea, container throughput
    if get_bytes is not None:  # dairy, hydropower inflow, freight, steel, customs imports: live runs only, like the World Bank sheet
        results.update(fetch_chain_extras(MacroStore(data_dir), get=get, sleep=sleep))
        results.update(fetch_chain_markets(MacroStore(data_dir), get=get, sleep=sleep))
        from investment_agent.market.customs_imports import fetch_customs_imports

        def post(url, body):  # the customs statistics list answers a JSON POST only
            import httpx
            response = httpx.post(url, json=body, timeout=30, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.text
        # Nhập khẩu dược theo tháng (Cục Hải quan) for Chuỗi giá trị Dược phẩm
        results.update(fetch_customs_imports(MacroStore(data_dir), post=post, get_bytes=get_bytes, sleep=sleep))
    from investment_agent.market.leading import fetch_central_baseline
    try:  # Tỷ giá trung tâm đầu năm, once a year
        from datetime import datetime as _dt
        from zoneinfo import ZoneInfo as _Zone
        results["central_baseline"] = fetch_central_baseline(MacroStore(data_dir), Path(data_dir), get=get,
                                                             today=_dt.now(_Zone("Asia/Ho_Chi_Minh")).date())
    except Exception as exc:
        results["central_baseline"] = f"error:{type(exc).__name__}"
    from investment_agent.market.leading import _get_with_retry
    from investment_agent.market.omo import OmoStore, omo_sync
    # Nghiệp vụ thị trường mở: the page shows only the latest session, so each run keeps it (Thanh khoản hệ thống)
    results["omo"] = omo_sync(OmoStore(data_dir), get=lambda url: _get_with_retry(get, url, sleep))
    from investment_agent.market.policy_rates import PolicyRateStore, policy_rates_sync
    # Hành lang lãi suất điều hành (MAI buổi 3): the policy rates once a day, the reserve requirement once a week
    results["policy_rates"] = policy_rates_sync(PolicyRateStore(data_dir), get=lambda url: _get_with_retry(get, url, sleep), today=_datetime.now(_VN).date())
    from investment_agent.market.fiscal import FiscalStore, fiscal_sync
    # Tài khóa (MAI buổi 3): the budget since January from Cục Thống kê's monthly report, once a day
    from functools import cache
    report = cache(lambda url: _get_with_retry(get, url, sleep))  # one download of the report serves both
    results["fiscal"] = fiscal_sync(FiscalStore(data_dir), get=report, today=_datetime.now(_VN).date())
    from investment_agent.market.quarterly import QuarterStore, quarterly_sync
    results["quarterly"] = quarterly_sync(QuarterStore(data_dir), get=report, today=_datetime.now(_VN).date())  # Bốn cú sốc cung – cầu
    from investment_agent.market.balance_of_payments import BopStore, bop_sync
    # Áp lực tỷ giá (MAI buổi 4): NHNN's quarterly balance once a day, IMF's quarters and monthly reserves once a week
    results["bop"] = bop_sync(BopStore(data_dir), get=lambda url: _get_with_retry(get, url, sleep), today=_datetime.now(_VN).date())


def financial_ratios_sync(data_dir: Path, get=None, today=None) -> int:
    """Exit 0 when every financial ticker asked (the watched ones and every HOSE bank) updated, 1 when some failed (each is reported)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from investment_agent.market.financial_ratios import INVESTMENT_SERVICES, FinancialRatioStore, fetch_financial_ratios
    from investment_agent.market.sectors import load_sectors
    from investment_agent.market.watchlist import load_watchlist
    if get is None:
        import httpx

        def get(url):
            response = httpx.get(url, timeout=60, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.text
    sectors = load_sectors(data_dir)[0]
    watched = {s: sectors.get(s) for s in load_watchlist(data_dir).symbols}
    # Trung vị ngành cho ngân hàng (owner, 27/11/2026): every HOSE bank too, so a bank is set against the others
    try:
        listing = json.loads((data_dir / "hose-listing.json").read_text(encoding="utf-8"))["listing"]
        sector_of = lambda s: (listing.get("icb_names") or {}).get((listing.get("icb_codes") or {}).get(s))  # noqa: E731
        banks = [s for s in listing["symbols"] if sector_of(s) == "Ngân hàng"]
        insurers = [s for s in listing["symbols"] if sector_of(s) == "Bảo hiểm"]  # every HOSE insurer too (27/11/2026)
        brokers = [s for s in listing["symbols"] if (listing.get("icb4_codes") or {}).get(s) == INVESTMENT_SERVICES]  # and securities firms
    except (OSError, ValueError, KeyError, TypeError):
        banks, brokers, insurers = [], [], []
    watched = {**{s: "Ngân hàng" for s in banks}, **{s: "Dịch vụ tài chính" for s in brokers}, **{s: "Bảo hiểm" for s in insurers}, **watched}
    mine = set(load_watchlist(data_dir).symbols)
    results = fetch_financial_ratios(FinancialRatioStore(data_dir / "financial-ratios"), watched, get=get,
                                     today=today or datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date())
    # only a watched ticker failing fails the step (and Tình trạng hệ thống); the other banks and brokers are reported, not alerted
    failed = {k: v for k, v in results.items() if v != "ok" and k in mine}
    others = sum(1 for k, v in results.items() if v != "ok" and k not in mine)
    print(json.dumps({"status": "ok" if not failed else "partial", "results": results, "unwatched_failed": others}))
    return 0 if not failed else 1


def valuation_check_sync(data_dir: Path, get=None, today=None) -> int:
    """Exit 0 when every watched ticker was read, 1 when some failed (each is reported)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from investment_agent.market.valuation_check import ValuationCheckStore, fetch_checks
    from investment_agent.market.watchlist import load_watchlist
    if get is None:
        import httpx

        def get(url):
            response = httpx.get(url, timeout=60, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.text
    results = fetch_checks(ValuationCheckStore(data_dir / "valuation-check"), list(load_watchlist(data_dir).symbols), get=get,
                           today=today or datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date())
    failed = {k: v for k, v in results.items() if v != "ok"}
    print(json.dumps({"status": "ok" if not failed else "partial", "read": len(results) - len(failed), "failed": failed}))
    return 0 if not failed else 1


def bank_notes_sync(data_dir: Path, get=None, sleep=None, force: bool = False) -> int:
    """Exit 0 when every due watched bank updated (or none was due), 1 when some failed (each is reported)."""
    import time

    from investment_agent.market.bank_notes import BankNoteStore, sync_bank_notes
    from investment_agent.market.sectors import load_sectors
    from investment_agent.market.watchlist import load_watchlist
    if get is None:
        import httpx

        def get(url):
            # This application's own name; no browser headers. Vietcap answers 418 to callers faster than its Crawl-delay.
            response = httpx.get(url, timeout=60, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.text
    sectors = load_sectors(data_dir)[0]
    watched = {s: sectors.get(s) for s in load_watchlist(data_dir).symbols}
    results = sync_bank_notes(BankNoteStore(data_dir / "bank-notes"), watched, get=get, sleep=sleep or time.sleep, force=force)
    failed = {k: v for k, v in results.items() if v.startswith("error")}
    print(json.dumps({"status": "ok" if not failed else "partial", "results": results}))
    return 0 if not failed else 1


def company_notes_sync(data_dir: Path, get=None, sleep=None) -> int:
    """Thuyết minh tự động (25/11/2026): exit 0 when every due company updated, waits its turn or has no notes at the source (counted as
    missing), 1 when one failed (each is reported)."""
    import time

    from investment_agent.market.company_notes import CompanyNoteStore, sync_company_notes
    from investment_agent.market.sectors import load_sectors
    from investment_agent.market.watchlist import load_watchlist
    if get is None:
        import httpx

        def get(url):
            # This application's own name; no browser headers. Vietcap answers 418 to callers faster than its Crawl-delay.
            response = httpx.get(url, timeout=60, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.text
    sectors = load_sectors(data_dir)[0]
    watched = {s: sectors.get(s) for s in load_watchlist(data_dir).symbols}
    # every other HOSE company, sectored by the listing's ICB level-2 names (owner, 26/11/2026)
    listing_path = data_dir / "hose-listing.json"
    listing = (json.loads(listing_path.read_text(encoding="utf-8")).get("listing") or {}) if listing_path.is_file() else {}
    icb, names = listing.get("icb_codes") or {}, listing.get("icb_names") or {}
    others = {s: names.get(icb[s], icb[s]) for s in listing.get("symbols") or [] if s in icb and s not in watched}
    results = sync_company_notes(CompanyNoteStore(data_dir / "company-notes"), watched, get=get, sleep=sleep or time.sleep, others=others)
    failed = {k: v for k, v in results.items() if v.startswith("error")}
    counts = {state: sum(1 for v in results.values() if v == state) for state in ("ok", "fresh", "missing", "later", "skipped")}
    print(json.dumps({"status": "ok" if not failed else "partial", **counts, "errors": failed}))
    return 0 if not failed else 1


def insider_docs_sync(data_dir: Path, *, limit: int = 30, read=None, now=None) -> int:
    """Số lượng từ văn bản HOSE (26/11/2026): exit 0 when every notice due was read (taken or not), 1 when a fetch failed or the
    machine has no Tesseract with Vietnamese (nothing is stored then, so the notice is tried again)."""
    import time
    from datetime import datetime, timezone

    from investment_agent.market.insider_docs import read_notice, sync_insider_docs
    from investment_agent.market.watchlist import load_watchlist
    if read is None:
        import httpx

        from investment_agent.insights.ocr import default_reader, with_ocr
        from investment_agent.insights.pdf import extract_pages
        ocr = default_reader()
        if ocr is None:
            print(json.dumps({"status": "error", "reason": "Tesseract with Vietnamese (vie) is not installed"}))
            return 1
        headers = {"User-Agent": "investment-agent/0.1 (personal use)"}

        def get_json(url):
            response = httpx.get(url, timeout=60, follow_redirects=False, headers=headers)
            response.raise_for_status()
            return response.json()

        def get_bytes(url):
            response = httpx.get(url, timeout=120, follow_redirects=False, headers=headers)
            response.raise_for_status()
            return response.content

        def pdf_text(data):
            pages, _, notes = with_ocr(data, extract_pages(data), read=ocr)
            if notes and not any(p.strip() for p in pages):
                raise RuntimeError(notes[0])  # OCR ran out of time or failed: try again next run
            return pages

        def image_text(data):
            return with_ocr(data, [""] * len(extract_pages(data)), read=ocr)[0]

        def read(nid, title):
            return read_notice(nid, title, get_json=get_json, get_bytes=get_bytes, pdf_text=pdf_text, image_text=image_text, sleep=time.sleep,
                               now=now or datetime.now(timezone.utc))
    out = sync_insider_docs(data_dir, list(load_watchlist(data_dir).symbols), read=read, limit=limit)
    print(json.dumps({"status": "ok" if not out["errors"] else "partial", **out}))
    return 0 if not out["errors"] else 1


_FILINGS_HEADERS = {"User-Agent": "investment-agent/0.1 (personal use)"}


class _Page(str):
    """A page's text that also carries the address it was redirected to (links resolve against it)."""
    url: str


def _filings_get_text(url: str, *, client=None) -> str:
    import httpx
    client = client or httpx.Client(timeout=60, follow_redirects=True, headers=_FILINGS_HEADERS)
    response = client.get(url)
    response.raise_for_status()
    page = _Page(response.text)
    page.url = str(response.url)
    return page


def _filings_get_bytes(url: str, *, client=None) -> bytes:
    """The file, or its first MAX_BYTES + 1 bytes when it is larger: the download stops there and sync_filings skips it as too big."""
    import httpx

    from investment_agent.market.filings import MAX_BYTES
    client = client or httpx.Client(timeout=60, follow_redirects=True, headers=_FILINGS_HEADERS)  # 60 s of silence, three tries: the 180 s a file is given
    data = bytearray()
    with client.stream("GET", url) as response:
        response.raise_for_status()
        for chunk in response.iter_bytes():
            data += chunk
            if len(data) > MAX_BYTES:
                break
    return bytes(data)


FILINGS_WAITING = "filings-waiting.json"  # how many files the last filings-sync left, for the morning's catch-up


def _held_tickers() -> set[str]:
    """The tickers held, from the owner's own records: used on this machine for an order of reading only, never printed or stored."""
    import os

    from investment_agent.api.auth import OwnerContext
    from investment_agent.repositories.firestore import personal_repository_from_env
    from investment_agent.services.drawdown import held_costs
    return set(held_costs(personal_repository_from_env(), OwnerContext(os.environ["FIREBASE_OWNER_UID"], "owner", "scheduler")))


def _read_held(held) -> tuple[set[str], bool]:
    """What `held` gives and whether it could be read: the owner's records out of reach never stop the reading of public files."""
    if held is None:
        return set(), False
    try:
        return held(), True
    except Exception:  # noqa: BLE001 - the usual order stands; the reason may carry personal details, so it is not told
        return set(), False


FILINGS_MINUTES, FILINGS_SEASON_MINUTES = 25, 40  # owner, 02/01/2027: forty for an evening in a reporting season (jobs/evening.py allows 45)


def _filings_minutes(now, catch_up: bool) -> int:
    from zoneinfo import ZoneInfo

    from investment_agent.market.reporting_season import season_quarter
    in_season = season_quarter(now.astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).date()) is not None
    return FILINGS_SEASON_MINUTES if in_season and not catch_up else FILINGS_MINUTES


def _nothing_to_catch_up(data_dir: Path) -> str | None:
    path = Path(data_dir) / FILINGS_WAITING
    return None if path.is_file() and json.loads(path.read_text(encoding="utf-8"))["pending"] else "nothing_waiting"


def filings_sync(data_dir: Path, *, limit: int = 60, minutes: int | None = None, catch_up: bool = False, held=None, get_text=None, get_bytes=None, read_pdf=None, now=None,
                 sleep=None) -> int:
    """Văn bản công bố (28/11/2026): exit 0 when every file tried was read or skipped for good, 1 when a file or a source page failed
    or the machine has no Tesseract with Vietnamese (nothing is read then). catch_up (Đọc bù văn bản, owner, 27/12/2026): the 08:30
    run, all year since 02/01/2027, skipped when the last run left nothing waiting. minutes: as _filings_minutes says when not given. held: gives the tickers held, read first; when it
    fails the usual order stands (held_first says which)."""
    from datetime import datetime, timezone

    from investment_agent.market.filings import MAX_PAGES, sync_filings
    from investment_agent.market.watchlist import load_watchlist
    now = now or datetime.now(timezone.utc)
    if catch_up and (reason := _nothing_to_catch_up(data_dir)):
        print(json.dumps({"status": "skipped", "reason": reason}))
        return 0
    if read_pdf is None:
        from investment_agent.insights.ocr import default_reader, needs_ocr, with_ocr
        from investment_agent.insights.pdf import extract_pages
        ocr = default_reader()
        if ocr is None:
            print(json.dumps({"status": "error", "reason": "Tesseract with Vietnamese (vie) is not installed"}))
            return 1

        def read_pdf(data):
            pages = extract_pages(data, max_pages=MAX_PAGES + 1)
            if len(pages) > MAX_PAGES:
                return pages, 0, []  # over the limit: skipped without spending OCR on it
            # 480 s of OCR plus a 180 s download fit the 600 s a file must have left in the step's budget
            sure = {}
            pages, read_by_ocr, notes = with_ocr(data, pages, read=ocr, max_pages=MAX_PAGES, max_seconds=480, sure=sure)
            if notes and not any(p.strip() for p in pages):
                raise RuntimeError(notes[0])  # OCR ran out of time or failed: tried again next night
            return pages, len(read_by_ocr), [i + 1 for i, text in enumerate(pages) if needs_ocr(text)], sure  # said, never hidden
    first, held_first = _read_held(held)
    out = sync_filings(data_dir, list(load_watchlist(data_dir).symbols), held=first, get_text=get_text or _filings_get_text,
                       get_bytes=get_bytes or _filings_get_bytes,
                       read_pdf=read_pdf, now=now, sleep=sleep, max_files=limit, budget_seconds=(minutes or _filings_minutes(now, catch_up)) * 60)
    (Path(data_dir) / FILINGS_WAITING).write_text(json.dumps({"at": now.isoformat(), "pending": out.get("pending", 0)}), encoding="utf-8")
    failed = bool(out["errors"] or out.get("page_errors"))
    from investment_agent.market.goodwill_notes import sync_goodwill  # Lợi thế thương mại từ BCTC (owner, 29/12/2026): from the files just read
    out = {**out, "held_first": held_first, "goodwill": sync_goodwill(data_dir, list(load_watchlist(data_dir).symbols))}
    failed = failed or bool(out["goodwill"]["errors"])
    print(json.dumps({"status": "partial" if failed else "ok", **out}, ensure_ascii=False))
    return 1 if failed else 0


def filings_reread(data_dir: Path, *, limit: int = 200, get_bytes=None, read_pages=None, now=None, sleep=None) -> int:
    """Đọc lại trang nằm ngang (20/12/2026): prints counts; exit 1 when a file failed or the machine has no Tesseract with Vietnamese."""
    from datetime import datetime, timezone

    from investment_agent.market.filings import MAX_PAGES, reread_garbled
    if read_pages is None:
        from investment_agent.insights.ocr import default_reader, with_ocr
        ocr = default_reader()
        if ocr is None:
            print(json.dumps({"status": "error", "reason": "Tesseract with Vietnamese (vie) is not installed"}))
            return 1

        def read_pages(data, pages, wanted):
            sure = {}
            texts, read, notes = with_ocr(data, pages, read=ocr, max_pages=MAX_PAGES, max_seconds=900, only=wanted, sure=sure)
            if read != wanted:
                raise RuntimeError(notes[0] if notes else "pages left unread")  # out of time: the file is tried again next time
            return texts, sure
    out = reread_garbled(data_dir, get_bytes=get_bytes or _filings_get_bytes, read_pages=read_pages, now=now or datetime.now(timezone.utc),
                         sleep=sleep, max_files=limit)
    print(json.dumps({"status": "partial" if out["errors"] else "ok", **out}, ensure_ascii=False))
    return 1 if out["errors"] else 0


def share_docs_sync(data_dir: Path, *, get_text=None, read_text=None, now=None, sleep=None) -> int:
    """Nhận số HOSE khi có văn bản xác nhận (25/12/2026): exit 0 when every disputed count was looked at (taken or not), 1 when a source
    failed (the held count stays, tried again next run) or the machine has no Tesseract with Vietnamese."""
    import time
    from datetime import datetime, timezone

    from investment_agent.market.providers.vndirect_market import _default_get
    from investment_agent.market.share_docs import MAX_PAGES, notice_pages, sync_share_docs
    from investment_agent.market.watchlist import load_watchlist
    sleep = sleep or time.sleep
    if read_text is None:
        import httpx

        from investment_agent.insights.ocr import default_reader, with_ocr
        from investment_agent.insights.pdf import pages_or_blank
        ocr = default_reader()
        if ocr is None:
            print(json.dumps({"status": "error", "reason": "Tesseract with Vietnamese (vie) is not installed"}))
            return 1

        def get(url):
            response = httpx.get(url, timeout=60, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response

        def pdf_text(data):
            pages, _, notes = with_ocr(data, pages_or_blank(data, max_pages=MAX_PAGES), read=ocr, max_pages=MAX_PAGES)
            if notes:
                raise RuntimeError(notes[0])  # a page left unread may hold the figure: try again next run
            return pages

        def read_text(nid):
            return notice_pages(nid, get_json=lambda u: get(u).json(), get_bytes=lambda u: get(u).content, pdf_text=pdf_text, sleep=sleep)
    out = sync_share_docs(data_dir, list(load_watchlist(data_dir).symbols), get_text=get_text or _default_get, read_text=read_text,
                          now=now or datetime.now(timezone.utc), sleep=sleep)
    print(json.dumps({"status": "partial" if out["errors"] else "ok", **out}, ensure_ascii=False))
    return 1 if out["errors"] else 0


def esop_news_sync(data_dir: Path, *, get_text=None, now=None, sleep=None) -> int:
    """Gợi ý đợt ESOP (13/12/2026): exit 0 when every ticker was listed, 1 when one failed (what it had stays). Prints counts only."""
    from datetime import datetime, timezone

    from investment_agent.market.esop_news import sync_esop_news
    from investment_agent.market.providers.vndirect_market import _default_get
    from investment_agent.market.watchlist import load_watchlist
    out = sync_esop_news(data_dir, list(load_watchlist(data_dir).symbols), get_text=get_text or _default_get,
                         now=now or datetime.now(timezone.utc), sleep=sleep)
    print(json.dumps({"status": "partial" if out["errors"] else "ok", **out}, ensure_ascii=False))
    return 1 if out["errors"] else 0


def holders_sync(data_dir: Path, *, people_fetch=None, get_text=None, now=None, sleep=None) -> int:
    """Đọc cổ đông và giao dịch nội bộ hằng đêm (15/12/2026): exit 0 when every ticker was read or still fresh, 1 when a source failed
    (the saved copy stays). Prints counts only, never the tickers."""
    import time
    from datetime import datetime, timezone

    from investment_agent.market.fundamentals import FundamentalsStore
    from investment_agent.market.holders_sync import sync_holders
    from investment_agent.market.providers.vndirect_market import _default_get
    from investment_agent.market.watchlist import load_watchlist

    def fetch(symbol: str) -> dict:  # as the ticker page's: the shares held in the fundamentals record give the foreign stake
        from investment_agent.market.providers.vndirect_data import company_people as vndirect_people
        shares = (FundamentalsStore(Path(data_dir) / "fundamentals").read(symbol) or {}).get("shares_outstanding")
        return vndirect_people(symbol, shares=shares)
    symbols, when = list(load_watchlist(data_dir).symbols), now or datetime.now(timezone.utc)
    out = sync_holders(Path(data_dir), symbols, people_fetch=people_fetch or fetch, get=get_text or _default_get, now=when, sleep=sleep or time.sleep)
    # Đổi lãnh đạo (15/12/2026): the changes of chair or CEO in VNDirect's personnel news, beside the officers
    from investment_agent.market.personnel_news import sync_personnel_news
    news = sync_personnel_news(Path(data_dir), symbols, get_text=get_text or _default_get, now=when, sleep=sleep or time.sleep)
    status = "partial" if out["status"] != "ok" or news["errors"] else "ok"
    print(json.dumps({**out, "status": status, "personnel": {"tickers": news["tickers"], "with_news": news["with_news"], "failed": len(news["errors"])}},
                     ensure_ascii=False))
    return 1 if status != "ok" else 0


def _whole_reader(data_dir: Path, seconds: float):
    """Every page's text of a file, a scanned page by OCR; a file that needs more time goes on from the pages read (whole_file)."""
    from investment_agent.insights.ocr import default_reader
    from investment_agent.insights.whole_file import FOLDER, read_whole
    whole_ocr = default_reader()
    return lambda data: read_whole(data, read=whole_ocr, seconds=seconds, folder=Path(data_dir) / FOLDER)


def statement_texts_sync(data_dir: Path, *, held=None, get_text=None, get_bytes=None, read_all=None, now=None, sleep=None) -> int:
    """Kho toàn văn BCTC (owner, 21/12/2026): exit 0 when every file tried was kept or left for good, 1 when one failed or the machine
    has no Tesseract with Vietnamese. held: as filings_sync, the tickers held first (owner, 27/12/2026)."""
    from datetime import datetime, timezone

    from investment_agent.market.statement_text import FILE_SECONDS, sync_statement_texts
    from investment_agent.market.watchlist import load_watchlist
    if read_all is None:
        from investment_agent.insights.ocr import default_reader
        if default_reader() is None:
            print(json.dumps({"status": "error", "reason": "Tesseract with Vietnamese (vie) is not installed"}))
            return 1
        read_all = _whole_reader(data_dir, FILE_SECONDS - 20)
    from investment_agent.market.fin_income_notes import wanted_years
    first, held_first = _read_held(held)
    symbols = sorted(load_watchlist(data_dir).symbols, key=lambda s: s not in first)  # stable: the usual order inside each part
    out = sync_statement_texts(data_dir, symbols, get_text=get_text or _filings_get_text, get_bytes=get_bytes or _filings_get_bytes,
                               read_all=read_all, now=now or datetime.now(timezone.utc), sleep=sleep,
                               wanted=wanted_years(data_dir, symbols))  # Kho toàn văn năm cũ (owner, 23/12/2026)
    failed = bool(out["errors"])
    print(json.dumps({"status": "partial" if failed else "ok", **out, "held_first": held_first}, ensure_ascii=False))
    return 1 if failed else 0


def audit_opinions_sync(data_dir: Path, *, held=None, get_text=None, get_bytes=None, read_pdf=None, read_all=None, now=None, sleep=None) -> int:
    """Ý kiến kiểm toán (13/12/2026): exit 0 when every file tried was read or left for good, 1 when a file or a list failed or the
    machine has no Tesseract with Vietnamese (nothing is read then). Then the latest annual file of each ticker whose comparative column
    says restated is read whole (Thuyết minh Số liệu so sánh, owner 21/12/2026: four files, 15 minutes a night), counted as doc_tron. held: as
    filings_sync, the tickers held first, the latest year still before older ones (owner, 27/12/2026)."""
    from datetime import datetime, timezone

    from investment_agent.market.audit_opinions import FULL_FILE_SECONDS, PAGES, sync_audit_opinions, sync_comparative_notes
    from investment_agent.market.watchlist import load_watchlist
    if read_pdf is None:
        from investment_agent.insights.ocr import default_reader
        from investment_agent.insights.whole_file import FOLDER, read_whole
        ocr = default_reader()
        if ocr is None:
            print(json.dumps({"status": "error", "reason": "Tesseract with Vietnamese (vie) is not installed"}))
            return 1

        def read_pdf(data):
            # a page with a few lines of text only (a signing stamp over a scan, 13/12/2026) is read by OCR too; pages time ran out on are
            # read the next night, never left out of the report kept (27/12/2026: 15 to 41 s of the 60 on an idle machine)
            return read_whole(data, read=ocr, seconds=60, folder=Path(data_dir) / FOLDER, max_pages=PAGES, enough=0)
    read_all = read_all or _whole_reader(data_dir, FULL_FILE_SECONDS - 20)
    first, held_first = _read_held(held)
    symbols = sorted(load_watchlist(data_dir).symbols, key=lambda s: s not in first)  # stable: the usual order inside each part
    now = now or datetime.now(timezone.utc)
    out = sync_audit_opinions(data_dir, symbols, get_text=get_text or _filings_get_text,
                              get_bytes=get_bytes or _filings_get_bytes, read_pdf=read_pdf, now=now, sleep=sleep)
    whole = sync_comparative_notes(data_dir, symbols, get_text=get_text or _filings_get_text, get_bytes=get_bytes or _filings_get_bytes,
                                   read_all=read_all, now=now, sleep=sleep)
    failed = bool(out["errors"]) or bool(whole["errors"])
    print(json.dumps({"status": "partial" if failed else "ok", **out, "doc_tron": whole, "held_first": held_first}, ensure_ascii=False))
    return 1 if failed else 0


def filings_check(url: str, *, get_text=None) -> int:
    """Before a company's page goes into data/report-sources.json: whether robots.txt allows reading it, and the consolidated
    statements and resolutions it links to. Exit 0 when allowed and something was found."""
    from urllib.parse import urljoin
    from urllib.robotparser import RobotFileParser

    from investment_agent.market.filings import classify, is_parent_only, label_date, links_on_page
    get_text = get_text or _filings_get_text
    robots = RobotFileParser()
    try:
        robots.parse(get_text(urljoin(url, "/robots.txt")).splitlines())
        allowed = "allow" if robots.can_fetch(_FILINGS_HEADERS["User-Agent"], url) else "disallow"
    except Exception as exc:  # noqa: BLE001 - no robots.txt (404, 410) allows all; any other failure allows nothing
        allowed = "allow" if getattr(getattr(exc, "response", None), "status_code", None) in (404, 410) else "disallow"
    out = {"url": url, "robots": allowed, "bctc": [], "nghi_quyet": []}
    if allowed == "disallow":
        print(json.dumps(out, ensure_ascii=False))
        return 1
    try:
        page = get_text(url)
        links = links_on_page(page, getattr(page, "url", url))
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({**out, "loi": f"error:{type(exc).__name__}"}, ensure_ascii=False))
        return 1
    for link in links:
        kind = classify(link["nhan"])
        if kind:
            out[kind].append({"nhan": link["nhan"], "ngay": label_date(link["nhan"], link["url"]), "url": link["url"]})
    days = {x["ngay"] for x in out["bctc"] if not is_parent_only(x["nhan"])}  # as filings-sync: parent-only goes when consolidated is there
    out["bctc"] = [x for x in out["bctc"] if not (is_parent_only(x["nhan"]) and x["ngay"] in days)]
    print(json.dumps(out, ensure_ascii=False))
    return 0 if allowed == "allow" and (out["bctc"] or out["nghi_quyet"]) else 1


def general_ratios_sync(data_dir: Path, *, limit: int = 60, symbols: list[str] | None = None, get=None, now=None) -> int:
    """Exit 0 when every ticker asked for came back or was empty, 1 when some failed (each is reported)."""
    from datetime import datetime, timezone
    from investment_agent.market.general_ratios import sync_general_ratios
    if get is None:
        import httpx

        def get(url):
            response = httpx.get(url, timeout=60, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.text
    out = sync_general_ratios(data_dir, get=get, now=now or datetime.now(timezone.utc), symbols=symbols, limit=limit)
    print(json.dumps(out))
    return 0 if out["status"] == "ok" else 1


def price_history_sync(data_dir: Path, *, limit: int = 60, symbols: list[str] | None = None, get=None, now=None, fetch=None, sleep=None) -> int:
    """Exit 0 when every ticker asked for came back or was empty, 1 when some failed (each is reported)."""
    from datetime import datetime, timezone
    from investment_agent.market.price_history import sync_index_sessions, sync_price_history
    if get is None:
        import httpx

        def get(url):
            response = httpx.get(url, timeout=60, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.text
    now = now or datetime.now(timezone.utc)
    out = sync_price_history(data_dir, get=get, now=now, symbols=symbols, limit=limit)
    try:
        out["index_sessions"] = sync_index_sessions(data_dir, get=get, now=now)["status"]  # one call: VN-Index days for phien_thieu
    except Exception as exc:  # noqa: BLE001 - reported; the price run still counts
        out["index_sessions"] = f"error:{type(exc).__name__}"
    try:
        out["trend_scale"] = _realign(data_dir, fetch, now, sleep)
    except Exception as exc:  # noqa: BLE001 - reported; the price run still counts
        out["trend_scale"] = f"error:{type(exc).__name__}"
    print(json.dumps(out))
    return 0 if out["status"] == "ok" else 1


def _realign(data_dir: Path, fetch, now, sleep) -> dict:
    """Kho giá Xu hướng: tickers whose stored past is on another scale than the long store's are read again whole."""
    import time
    from zoneinfo import ZoneInfo
    from investment_agent.market.trend_scale import realign
    if fetch is None:
        from investment_agent.market.providers.vnstock_adapter import VnstockProvider
        provider = VnstockProvider()

        def fetch(symbol, start, end):
            return provider.fetch_closes(symbol, start, end, interval="1D", index=False)
    return realign(data_dir, fetch=fetch, today=now.astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).date(), sleep=sleep or time.sleep)


def clear_rules_save(data_dir: Path, *, now=None) -> int:
    from datetime import datetime, timezone
    from investment_agent.market.clear_rules import rules_board, save_board
    from investment_agent.market.rule_checks import VN, read_rule_checks
    from investment_agent.market.watchlist import load_watchlist
    from investment_agent.services.flow_board import stored_bars
    at = (now or datetime.now(timezone.utc)).astimezone(VN)
    board = rules_board(data_dir, list(load_watchlist(data_dir).symbols), stored_bars(data_dir, opens=True), read_rule_checks(data_dir), at)
    print(json.dumps({"status": save_board(data_dir, board), "date": board["date"], "rules": len(board["rules"]), "tickers": len(board["rows"]), "short": len(board["short"]), "missing": len(board["missing"])}))
    return 0


def oil_shocks_sync(data_dir: Path, *, get=None, now=None) -> int:
    """Exit 0 when this month's result is kept or already was, 1 when it could not be made."""
    from datetime import datetime, timezone
    from investment_agent.market.fred import with_fred
    from investment_agent.market.oil_shocks import sync_oil_shocks
    if get is None:
        import httpx

        def fetch(url):
            response = httpx.get(url, timeout=60, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.text
        get = with_fred(fetch)
    out = sync_oil_shocks(data_dir, get=get, now=now or datetime.now(timezone.utc))
    print(json.dumps(out))
    return 1 if out["status"] == "error" else 0


def rule_checks_sync(data_dir: Path, *, get=None, now=None, sleep=None) -> int:
    """Exit 0 when this month's results are kept or already were, 1 when they could not be made."""
    import time
    from datetime import datetime, timezone
    from investment_agent.market.rule_checks import sync_rule_checks
    if get is None:
        import httpx

        def get(url):
            response = httpx.get(url, timeout=60, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.text
    out = sync_rule_checks(data_dir, get=get, now=now or datetime.now(timezone.utc), sleep=sleep or time.sleep)
    print(json.dumps(out))
    return 1 if out["status"] == "error" else 0


def index_valuation_sync(data_dir: Path, get=None, today=None) -> int:
    """Exit 0 when the four index series updated, 1 when some failed (each is reported)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from investment_agent.market.index_valuation import fetch_index_valuation
    from investment_agent.market.series import SeriesStore
    if get is None:
        import httpx

        def get(url):
            response = httpx.get(url, timeout=60, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.text
    today = today or datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date()
    results = fetch_index_valuation(SeriesStore(data_dir / "index-valuation"), get=get, today=today)
    failed = {k: v for k, v in results.items() if v != "ok"}
    print(json.dumps({"status": "ok" if not failed else "partial", "results": results}))
    return 0 if not failed else 1


def industries(symbols: list[str], output: Path, provider=None, today=None, get=None) -> int:
    """ICB level-2 sectors of the watched tickers. Without a provider: VNDirect's classification, named as the application names
    sectors (the names in hose-listing.json, which decide banks, securities firms and insurers). A ticker already classified keeps
    its sector; where VNDirect classifies it differently, the difference is reported for the owner, not applied."""
    from datetime import date
    if provider is None:
        from investment_agent.market.providers import vndirect_data as vd
        today = today or date.today()
        saved = _read_json(output).get("sectors", {})
        names = (_read_json(Path(output).parent / "hose-listing.json").get("listing") or {}).get("icb_names", {})
        found = vd.sector_codes(get=get or vd.default_get)
        mapped = {s: names.get(code, vnd_name) for s, (code, vnd_name) in found.items()}
        sectors, added, differ = {}, [], []
        for s in symbols:
            if s in saved:
                sectors[s] = saved[s]
                if s in mapped and mapped[s] != saved[s]:
                    differ.append({"symbol": s, "kept": saved[s], "vndirect": mapped[s]})
            elif s in mapped:
                sectors[s] = mapped[s]
                added.append(s)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps({"as_of": today.isoformat(), "source": "vndirect:finfo", "level": 2, "sectors": dict(sorted(sectors.items()))},
                                     ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(json.dumps({"status": "ok", "classified": len(sectors), "added": sorted(added), "unclassified": sorted(set(symbols) - set(sectors)),
                          "differ": differ}, ensure_ascii=False))
        return 0
    from investment_agent.market.providers.vnstock_adapter import ProviderUnavailable
    try:
        sectors = provider.industry_map(symbols, level=2)
    except ProviderUnavailable as exc:
        print(json.dumps({"status": "not_configured", "reason": str(exc)}, ensure_ascii=False))
        return 2
    output.parent.mkdir(parents=True, exist_ok=True)
    payload = {"as_of": (today or date.today()).isoformat(), "source": "vnstock:vci", "level": 2, "sectors": dict(sorted(sectors.items()))}
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"status": "ok", "classified": len(sectors), "unclassified": len(set(symbols) - set(sectors))}))
    return 0


MINUTE_LIMIT_WAIT = 60  # Vnstock Cộng đồng: 60 calls a minute; a ticker refused for it is tried once more after the minute has passed
GAP_DAYS = 45  # a watched ticker lacking a session this recent is read from that session on (owner, 26/12/2026)
TRANSIENT_WAIT = 5  # seconds before a ticker that timed out is asked again (owner, 23/12/2026)


def market_sync(symbols: list[str], data_dir: Path, calendar_path: Path, days: int, provider=None, today=None, index: bool = False,
                sleep=None) -> int:
    import time
    from datetime import date, timedelta, timezone
    from investment_agent.market.prices import PriceStore, ingest
    from investment_agent.market.providers.vnstock_adapter import ProviderUnavailable, VnstockProvider
    provider = provider or VnstockProvider()
    today = today or date.today()
    cal = load_calendar(calendar_path)
    store = PriceStore(data_dir)
    start = max(today - timedelta(days=days), cal.first)
    loaded, failed = 0, []
    sleep = sleep or time.sleep

    def since(symbol: str) -> date:
        """`start`, or the first session of the last GAP_DAYS the store lacks: a ticker new to the watchlist, or back on it, has no
        volume for the weeks it was away. A session it did not trade only makes the one call wider."""
        floor, before = max(today - timedelta(days=GAP_DAYS), cal.first), min(start - timedelta(days=1), cal.last)
        if index or before < floor:
            return start
        stored = store.latest(symbol.strip().upper())
        return next((d for d in cal.sessions(floor, before) if d not in stored), start)

    def one(symbol: str) -> int:
        fetch, begin = provider.fetch_index if index else provider.fetch_prices, since(symbol)
        bars = [b for b in fetch(symbol, begin, today) if cal.first <= b.session_date <= cal.last and cal.is_session(b.session_date)]
        if not bars:
            return 0
        # The scheduler syncs several times a day: unchanged prices add nothing, restated ones
        # become a new revision named by observation time rather than colliding with today's.
        stored = store.latest(bars[0].entity_id)
        if all(b.session_date in stored and _same_bar(b, stored[b.session_date][0]) for b in bars):
            return 0
        observed = bars[0].observed_at.astimezone(timezone.utc)
        ingest(store, cal, bars, revision_id=f"vnstock-{observed:%Y%m%dT%H%M%S}-{begin:%Y%m%d}")
        return len(bars)

    from investment_agent.market.leading import _transient
    limited = False
    for attempt in (1, 2):
        retry = []
        for symbol in symbols:
            try:
                loaded += one(symbol)
            except ProviderUnavailable as exc:
                print(json.dumps({"status": "not_configured", "reason": str(exc)}, ensure_ascii=False))
                return 2
            except Exception as exc:  # one failing symbol does not stop the others
                code = getattr(exc, "code", type(exc).__name__)
                if attempt == 1 and "MINUTE_LIMIT" in str(code):
                    retry.append(symbol)
                    limited = True
                elif attempt == 1 and _transient(exc):  # Thử lại khi hết giờ chờ (owner, 23/12/2026): a timeout, a dropped connection
                    retry.append(symbol)
                else:
                    failed.append({"symbol": symbol, "error": code})
        if not retry:
            break
        sleep(MINUTE_LIMIT_WAIT if limited else TRANSIENT_WAIT)
        symbols = retry
    print(json.dumps({"status": "ok" if not failed else "partial", "bars": loaded, "failed": failed}))
    return 0 if not failed else 1


def run_backup(data_dir: Path, backup_dir: Path, kind: str) -> int:
    import os
    from datetime import datetime, timezone

    from investment_agent.api.auth import OwnerContext
    from investment_agent.operations.backup import BackupError, backup_key_from_env, create_backup, due_backup_kind, export_personal, prune_backups
    from investment_agent.repositories.firestore import personal_repository_from_env
    from investment_agent.repositories.personal import RepositoryUnavailable

    now = datetime.now(timezone.utc)
    if kind == "auto":
        kind = due_backup_kind(backup_dir, now)
        if kind is None:
            print(json.dumps({"status": "skipped", "reason": "not_due"}))
            return 0
    try:  # backups get copied off this machine: without a usable key, none is written
        key = backup_key_from_env()
    except BackupError:
        key = None
    if key is None:
        print(json.dumps({"status": "not_configured", "reason": "backup_key_missing"}))
        return 2
    try:
        repo = personal_repository_from_env()
        export = export_personal(repo, OwnerContext(os.environ["FIREBASE_OWNER_UID"], "owner", "backup"), now=now)
    except (RepositoryUnavailable, KeyError):
        # A local-only copy is not a full backup: the personal source of truth is Firestore.
        print(json.dumps({"status": "not_configured", "reason": "personal_export_unavailable"}))
        return 2
    manifest = create_backup(data_dir, backup_dir, personal_export=export, now=now, kind=kind, encryption_key=key)
    removed = prune_backups(backup_dir)
    print(json.dumps({"status": "ok", "backup": manifest.path.name, "files": len(manifest.files), "pruned": len(removed)}))
    return 0


def scheduled_run(calendar_path: Path, data_dir: Path) -> int:
    """Prints a JSON summary without secrets. Exit 2 when configuration is missing; nothing runs then."""
    import os
    from datetime import datetime, timezone

    import httpx

    from investment_agent.api.auth import OwnerContext
    from investment_agent.jobs.runner import JobStore, LeaseBusy
    from investment_agent.jobs.schedule import scheduled_tick
    from zoneinfo import ZoneInfo

    from investment_agent.market.prices import PriceStore
    from investment_agent.market.view import EmptyMarket, StoreMarket
    VN = ZoneInfo("Asia/Ho_Chi_Minh")
    from investment_agent.notifications.outbox import DeliveryStore
    from investment_agent.notifications.telegram import TelegramSender
    from investment_agent.repositories.firestore import personal_repository_from_env
    from investment_agent.repositories.personal import RepositoryUnavailable
    from investment_agent.settings import Settings

    try:
        cal = load_calendar(calendar_path)
        repo = personal_repository_from_env()
    except (OSError, ValueError, KeyError, RepositoryUnavailable) as exc:
        print(json.dumps(_not_configured(exc), ensure_ascii=False))
        return 2
    settings = Settings.from_env()
    sender = TelegramSender(settings.telegram_bot_token, client=httpx.Client()) if settings.telegram_bot_token else None
    owner = OwnerContext(os.environ["FIREBASE_OWNER_UID"], "owner", "scheduler")
    try:
        market = StoreMarket(PriceStore(data_dir), cal, today=lambda: datetime.now(VN).date()) if (data_dir / "prices").exists() else EmptyMarket()
        from investment_agent.market.leading import MacroStore, load_indicators, macro_reminders
        reminders = macro_reminders(load_indicators(), MacroStore(data_dir), today=datetime.now(VN).date())
        from investment_agent.brief.view import market_for_session
        from investment_agent.services.holdings_view import held_from_repo
        from investment_agent.services.telegram_pairing import ask_buttons
        try:
            held = held_from_repo(repo, owner)
        except RepositoryUnavailable:
            held = set()
        result = scheduled_tick(repo=repo, owner=owner, market=market, jobs=JobStore(data_dir / "jobs.sqlite"), reminders=reminders,
                                market_for=market_for_session(data_dir, held), keyboard=ask_buttons(data_dir),
                                deliveries=DeliveryStore(data_dir / "deliveries.sqlite"), sender=sender, cal=cal,
                                now=datetime.now(timezone.utc), worker_id=f"scheduler-{os.getpid()}")
    except LeaseBusy:
        print(json.dumps({"status": "busy"}))
        return 0
    except RepositoryUnavailable:
        print(json.dumps({"status": "repository_unavailable"}))
        return 1
    d = result.decision
    print(json.dumps({"status": "ok", "run": d.run, "reason": d.reason, "session": d.session_date.isoformat() if d.session_date else None,
                      "missed_sessions": d.missed_sessions, "reports": result.statuses, "delivered": len(result.delivered)}))
    return 0


def _drawdown_run(data_dir: Path, repo, owner, *, send) -> dict:
    """Kế hoạch sụt giảm: the price history is filled whatever send does; send returning False leaves the reminders due."""
    import time
    import uuid

    from investment_agent.market.providers.vnstock_adapter import VnstockProvider
    from investment_agent.services.drawdown import drawdown_run
    provider = VnstockProvider()  # daily closes from VNDirect since Vnstock 6.0.0 (thousand đồng, adjusted, as before)

    def fetch(symbol, start, end):
        time.sleep(0.3)
        return provider.fetch_closes(symbol, start, end, interval="1D", index=False)
    return drawdown_run(repo, owner, data_dir, fetch=fetch, send=send, request_id=f"drawdown-{uuid.uuid4().hex[:16]}")


def _listed(data_dir: Path) -> list[str]:
    """Every HOSE listed company, for Beta theo ngành and P/E, P/B cùng ngành toàn sàn (owner, 16/12/2026)."""
    import re
    path = Path(data_dir) / "hose-listing.json"
    listing = json.loads(path.read_text(encoding="utf-8")).get("listing") or {} if path.is_file() else {}
    return [s for s in listing.get("symbols") or [] if re.fullmatch(r"[A-Z0-9]{3,10}", str(s))]


def beta_sync(data_dir: Path, get=None, sleep=None) -> int:
    """Exit 0 when the call succeeded (tickers without a beta are listed), 1 when it failed. A timeout, a dropped connection, a 429 or a
    5xx is asked again after 2 and 5 seconds (Thử lại khi hết giờ chờ, owner 23/12/2026)."""
    import time
    from investment_agent.market.beta import BetaStore, fetch_betas
    from investment_agent.market.leading import with_retries
    from investment_agent.market.watchlist import load_watchlist
    if get is None:
        import httpx

        def get(url):
            response = httpx.get(url, timeout=60, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.text
    try:
        out = fetch_betas(BetaStore(data_dir), list(load_watchlist(data_dir).symbols), get=with_retries(get, sleep or time.sleep), market=_listed(data_dir))
    except Exception as exc:
        print(json.dumps({"status": "error", "reason": type(exc).__name__}))
        return 1
    print(json.dumps(out))
    return 0


def erp_sync_cli(data_dir: Path, get=None) -> int:
    """Exit 0 when the premium and the rating table are stored or still fresh, 1 when either could not be read (the old value stays)."""
    from datetime import datetime, timezone

    from investment_agent.market.erp import ErpStore, erp_sync
    if get is None:
        import httpx

        def get(url):
            response = httpx.get(url, timeout=60, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.content, response.headers.get("last-modified")
    now = datetime.now(timezone.utc)
    out = erp_sync(ErpStore(data_dir), get=get, now=now)
    # Xếp hạng tổng hợp (CGBA buổi 6 phần 2, 19/12/2026): Damodaran's interest-coverage table, the same site and the same weekly pace
    from investment_agent.market.synthetic_rating import RatingStore, rating_sync
    rating = rating_sync(RatingStore(data_dir), get=get, now=now)
    print(json.dumps({**out, "synthetic_rating": rating}, ensure_ascii=False))
    return 1 if out["status"] == "error" or rating["status"] == "error" else 0


def fund_nav_sync_cli(data_dir: Path, *, post=None) -> int:
    """Public fund NAVs for Sổ tài sản's fund rows; the request names no fund, so nothing about the owner is sent."""
    from datetime import datetime, timezone

    from investment_agent.market.fund_nav import FundNavStore, fund_nav_sync
    if post is None:
        import httpx

        def post(url, body):
            response = httpx.post(url, json=body, timeout=30, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.json()
    now = datetime.now(timezone.utc)
    out = fund_nav_sync(FundNavStore(data_dir), post=post, now=now)
    if out["status"] == "ok":  # Điểm khách quan của quỹ: this month's snapshot, for the trend
        from zoneinfo import ZoneInfo

        from investment_agent.domain.fund_score import fund_scores, record_scores
        from investment_agent.market.fund_nav import fund_history, fund_profiles
        record_scores(data_dir, now.astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).strftime("%Y-%m"),
                      fund_scores(fund_profiles(data_dir), fund_history(data_dir)))
        from investment_agent.market.bond_fund_years import refresh_bond_fund_years  # Mức lời khi để yên (owner, 26/12/2026), about once a month
        out["bond_years"] = refresh_bond_fund_years(Path(data_dir), post=post, today=now.astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).date())
        from investment_agent.market.strategy_funds import refresh_strategy_funds  # Sáu chiến lược của bài, about once a month
        out["strategy_funds"] = refresh_strategy_funds(Path(data_dir), post=post, today=now.astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).date())
    print(json.dumps(out))
    return 1 if out["status"] == "error" else 0


def index_closes_cli(data_dir: Path, *, get=None, today=None, sleep=None) -> int:
    """Rebuilds VNINDEX-1d and VN30-1d in points; the files held before are copied into backups/index-closes-<date>/ first."""
    import shutil
    import time
    from datetime import date

    from investment_agent.market.index_closes import rebuild_index_history
    from investment_agent.market.series import SeriesStore
    if get is None:
        import httpx

        def get(url: str) -> str:
            response = httpx.get(url, timeout=60, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.text
    today = today or date.today()
    store = SeriesStore(Path(data_dir) / "trend-sources")
    backup = Path(data_dir).parent / "backups" / f"index-closes-{today.isoformat()}"
    results = []
    for index in ("VNINDEX", "VN30"):
        held = store.root / f"{index}-1d.json"
        if held.is_file():
            backup.mkdir(parents=True, exist_ok=True)
            shutil.copy2(held, backup / held.name)
        try:
            results.append(rebuild_index_history(store, index, get=get, today=today, sleep=sleep or time.sleep))
        except Exception as exc:  # noqa: BLE001 - a source down leaves the series as it was
            results.append({"status": "error", "reason": type(exc).__name__, "index": index})
    print(json.dumps({"results": results, "backup": str(backup)}, ensure_ascii=False))
    return 0 if all(r["status"] == "ok" for r in results) else 1


def _today():
    """Today in Vietnam."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    return datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date()


def _rid(name: str) -> str:
    """A request id for one write of a scheduled step."""
    import uuid
    return f"{name}-{uuid.uuid4().hex[:16]}"


def _telegram_step(data_dir: Path, body) -> int:
    """A step that only sends: skipped (nothing personal is read) while scheduled delivery is off, else body(send, repo, owner)'s
    result is printed (counts only). Always exit 0: a failed note is the step's own business to retry."""
    telegram = _scheduled_telegram(data_dir)
    if telegram is None:
        print(json.dumps({"status": "skipped", "reason": "scheduled_delivery_off"}))
        return 0
    print(json.dumps(body(*telegram)))
    return 0


def thesis_lights_cli(data_dir: Path) -> int:
    """Chỉ báo luận điểm after the close; skipped (nothing is read) while scheduled delivery is off."""
    from investment_agent.services.thesis_model import check_lights
    return _telegram_step(data_dir, lambda send, repo, owner: check_lights(repo, owner, data_dir, send=send, today=_today(),
                                                                           request_id=_rid("thesis-lights")))


def receivable_alerts_cli(data_dir: Path) -> int:
    """Nhắc dấu hiệu phải thu mới on held tickers; skipped while scheduled delivery is off. The held tickers are read here only."""
    from investment_agent.services.drawdown import held_costs
    from investment_agent.services.receivable_signs import SIGNS, receivable_signs
    from investment_agent.services.sign_alerts import check_signs
    return _telegram_step(data_dir, lambda send, repo, owner: check_signs(data_dir, rows=receivable_signs(data_dir), held=set(held_costs(repo, owner)),
                                                                          titles=dict(SIGNS), send=send))


def own_rule_alerts_cli(data_dir: Path) -> int:
    """Nhắc nhiều quy tắc xấu riêng on held tickers; skipped while scheduled delivery is off. The held tickers are read here only."""
    from investment_agent.market.rule_checks import read_rule_checks
    from investment_agent.services.drawdown import held_costs
    from investment_agent.services.own_rule_alerts import check_own_rules
    return _telegram_step(data_dir, lambda send, repo, owner: check_own_rules(data_dir, held=set(held_costs(repo, owner)), checks=read_rule_checks(data_dir), send=send))


def source_alerts_cli(data_dir: Path) -> int:
    """Nhắc lỗi nguồn; while scheduled delivery is off nothing is sent but the counts still move, and the note goes once delivery is on."""
    from investment_agent.services.source_alerts import check_sources, macro_labels

    telegram = _scheduled_telegram(data_dir)
    out = check_sources(data_dir, send=telegram[0] if telegram else (lambda text: False), labels=macro_labels())
    print(json.dumps(out))
    return 0


def signal_runs_alerts_cli(data_dir: Path) -> int:
    """Nhắc chuỗi tín hiệu; a note not sent (delivery off) is tried again on the next run."""
    from investment_agent.services.signal_runs import check_runs
    try:
        telegram = _scheduled_telegram(data_dir)
    except Exception:
        telegram = None
    print(json.dumps(check_runs(Path(data_dir), send=telegram[0] if telegram else (lambda text: False))))
    return 0


def sjc_gap_alerts_cli(data_dir: Path) -> int:
    """Nhắc chênh lệch vàng SJC: skipped while scheduled delivery is off or no threshold is set."""
    from investment_agent.services.sjc_gap import check_sjc_gap, read_threshold
    return _telegram_step(data_dir, lambda send, repo, owner: check_sjc_gap(Path(data_dir), threshold=read_threshold(repo, owner)[0], send=send))


def us_calendar_cli(data_dir: Path) -> int:
    """Lịch vĩ mô Mỹ: the Fed and BLS calendars read once a day (public pages), then one Telegram note an event the day before."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from investment_agent.market.us_calendar import FILE, refresh_us_calendar, remind_us_calendar
    today = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date()
    path = Path(data_dir).joinpath(*FILE)
    fresh = (json.loads(path.read_text(encoding="utf-8")).get("updated_on") == today.isoformat()) if path.is_file() else False
    out = {"refresh": "today" if fresh else refresh_us_calendar(Path(data_dir), today=today)}
    try:
        telegram = _scheduled_telegram(data_dir)
    except Exception:
        telegram = None
    out["remind"] = remind_us_calendar(Path(data_dir), send=telegram[0] if telegram else (lambda text: False), today=today)
    # Lộ trình Fed dự kiến (spec 2026-12-11): the FOMC's projections read once a day, one note a new round.
    from investment_agent.market.fed_path import FILE as FED_FILE, refresh_fed_path, remind_fed_path
    fed_file = Path(data_dir).joinpath(*FED_FILE)
    fed_fresh = fed_file.is_file() and json.loads(fed_file.read_text(encoding="utf-8")).get("updated_on") == today.isoformat()
    out["fed_path"] = "today" if fed_fresh else refresh_fed_path(Path(data_dir), today=today)
    out["fed_path_remind"] = remind_fed_path(Path(data_dir), send=telegram[0] if telegram else (lambda text: False))
    # Tăng trưởng GDP Việt Nam (spec 2026-12-11): the World Bank's yearly figures, read once a day.
    from investment_agent.market.vn_gdp import FILE as GDP_FILE, refresh_vn_gdp
    gdp_file = Path(data_dir).joinpath(*GDP_FILE)
    gdp_fresh = gdp_file.is_file() and json.loads(gdp_file.read_text(encoding="utf-8")).get("updated_on") == today.isoformat()
    out["vn_gdp"] = "today" if gdp_fresh else refresh_vn_gdp(Path(data_dir), today=today)
    from investment_agent.market.public_debt import refresh_external  # Nợ công (spec 2026-12-20): the World Bank's external part, once a day
    out["public_debt"] = refresh_external(Path(data_dir), today=today)
    from investment_agent.market.vn_cpi_year import refresh_vn_cpi_year  # Thử mốc tự do bằng lịch sử (spec 2026-12-26), once a day
    out["vn_cpi_year"] = refresh_vn_cpi_year(Path(data_dir), today=today)
    from investment_agent.market.vn_deposit_year import refresh_vn_deposit_year  # Mua một lần, mua đều (owner, 26/12/2026), once a day
    out["vn_deposit_year"] = refresh_vn_deposit_year(Path(data_dir), today=today)
    from investment_agent.market.sjc_year_end import refresh_sjc_daily  # Mức lời khi để yên (owner, 26/12/2026), once a day
    out["sjc_daily"] = refresh_sjc_daily(Path(data_dir), today=today)
    from investment_agent.market.index_turnover import refresh_turnover  # Kịch bản giải ngân P × Q (owner, 26/12/2026)
    out["index_turnover"] = refresh_turnover(Path(data_dir))
    from investment_agent.market.margin_loans import refresh_margin_loans  # Dư nợ cho vay của công ty chứng khoán (owner, 01/01/2027), once a day
    out["margin_loans"] = refresh_margin_loans(Path(data_dir), today=today)
    from investment_agent.market.hnx_yield import refresh_yield_months  # Lợi suất 10 năm cuối tháng (owner, 26/12/2026), a month asked once
    from investment_agent.market.series import SeriesStore
    out["hnx_yield"] = refresh_yield_months(Path(data_dir), sessions=[t.date() for t, _ in SeriesStore(Path(data_dir) / "trend-sources").read("VNINDEX-1d")], today=today)
    from investment_agent.market.vnindex_dividend import refresh_dividend_years  # its stocks' dividends, once a year
    out["vnindex_dividend"] = refresh_dividend_years(Path(data_dir), today=today)
    print(json.dumps(out, ensure_ascii=False))
    return 0


def calendar_watch_cli(data_dir: Path) -> int:
    """Dò lịch giao dịch HOSE; a note not sent (delivery off) is tried again on the next run."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from investment_agent.domain.pinned import CONFIG_DIR
    from investment_agent.services.calendar_watch import watch_calendar

    telegram = _scheduled_telegram(data_dir)
    out = watch_calendar(Path(data_dir), CONFIG_DIR, send=telegram[0] if telegram else (lambda text: False),
                         today=datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date())
    print(json.dumps(out))
    return 0


def macro_alerts_cli(data_dir: Path) -> int:
    """Nhắc vĩ mô: Đèn tín hiệu rủi ro vĩ mô and Nhắc thanh khoản và tỷ giá in one note; skipped while scheduled delivery is off."""
    from investment_agent.services.macro_alerts import macro_alerts_run
    return _telegram_step(data_dir, lambda send, repo, owner: macro_alerts_run(data_dir, today=_today(), send=send))


def macro_events_cli(data_dir: Path) -> int:
    """Lịch vĩ mô: the reminder the day before; skipped (the list is not read) while scheduled delivery is off."""
    from investment_agent.services.macro_events import remind
    return _telegram_step(data_dir, lambda send, repo, owner: remind(repo, owner, send=send, today=_today(), request_id=_rid("macro-events")))


def fund_holdings_sync_cli(data_dir: Path, *, post=None, get=None) -> int:
    """Every fund's published holdings (Fmarket); every fund is read, so nothing tells which ones the owner holds."""
    from datetime import datetime, timezone

    import httpx

    from investment_agent.market.fund_holdings import FundHoldingsStore, fund_holdings_sync
    headers = {"User-Agent": "investment-agent/0.1 (personal use)"}
    if post is None:
        def post(url, body):
            response = httpx.post(url, json=body, timeout=30, follow_redirects=False, headers=headers)
            response.raise_for_status()
            return response.json()
    if get is None:
        def get(url):
            response = httpx.get(url, timeout=30, follow_redirects=False, headers=headers)
            response.raise_for_status()
            return response.text
    out = fund_holdings_sync(FundHoldingsStore(data_dir), post=post, get=get, now=datetime.now(timezone.utc))
    print(json.dumps(out))
    return 1 if out["status"] == "error" else 0


def gold_price_sync_cli(data_dir: Path, *, get=None) -> int:
    """Phú Quý's and Ngọc Thịnh's public gold price tables for Sổ tài sản's gold rows; the request names nothing about the owner."""
    from datetime import datetime, timezone

    from investment_agent.market.gold_price import GoldPriceStore, gold_price_sync, ngoc_thinh_sync
    if get is None:
        import httpx

        def get(url):
            response = httpx.get(url, timeout=30, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
            response.raise_for_status()
            return response.text
    now = datetime.now(timezone.utc)
    parts = {"Phú Quý": gold_price_sync(GoldPriceStore(data_dir), get=get, now=now), "Ngọc Thịnh": ngoc_thinh_sync(data_dir, get=get, now=now)}
    failed = [f"{shop}: {p['reason']}" for shop, p in parts.items() if p["status"] == "error"]
    out = {"status": "error" if failed else "ok", "kinds": sum(p.get("kinds", 0) for p in parts.values()), **({"reason": "; ".join(failed)} if failed else {})}
    print(json.dumps(out, ensure_ascii=False))
    return 1 if out["status"] == "error" else 0


def quarter_alerts_cli(data_dir: Path) -> int:
    """Báo cáo quý mới over Telegram; skipped entirely while scheduled delivery is off, so turning it on starts from a baseline."""
    from investment_agent.services.quarter_alerts import quarter_alerts_run
    return _telegram_step(data_dir, lambda send, repo, owner: quarter_alerts_run(data_dir, send=send, repo=repo, owner=owner))


def _part_sender(sender, chat_id: str, data_dir: Path):
    """Send a note in parts that are never sent twice: parts left after a failure go out first next time (see PartSender)."""
    from investment_agent.notifications.part_sender import PartSender
    return PartSender(lambda part: sender.send(chat_id, part).status == "sent", Path(data_dir) / "alerts" / "telegram_pending.json")


def lights_check_cli(data_dir: Path) -> int:
    """Bảng đèn chỉ báo sớm: Telegram when a colour changes; skipped while scheduled delivery is off."""
    from investment_agent.services.early_lights import lights_check
    return _telegram_step(data_dir, lambda send, repo, owner: lights_check(repo, owner, data_dir, send=send, today=_today()))


def health_check_cli(data_dir: Path, telegram=None) -> int:
    """Compares the report with what was announced; Firestore and Telegram are touched only when something changed. Exit 0 either way:
    a problem found is the check working."""
    from datetime import datetime, timezone

    from investment_agent.domain.pinned import CONFIG_DIR
    from investment_agent.services.system_health import alert_changes, health_report, render_changes
    now = datetime.now(timezone.utc)
    try:  # the brief check needs this year's trading calendar; without it the other checks still run
        calendar = load_calendar(CONFIG_DIR / f"trading-calendar-hose-{now.year}.json")
    except (OSError, ValueError, KeyError):
        calendar = None
    report = health_report(data_dir, now=now, calendar=calendar)
    new, recovered = alert_changes(report["problems"], data_dir, save=False, known=report["known"])
    if not new and not recovered:
        print(json.dumps({"status": "ok", "problems": len(report["problems"]), "sent": False}))
        return 0
    chosen = telegram(data_dir) if telegram else _scheduled_telegram(data_dir)
    if chosen is None:
        print(json.dumps({"status": "skipped", "reason": "scheduled_delivery_off", "problems": len(report["problems"])}))
        return 0
    sent = bool(chosen[0](render_changes(new, recovered)))
    if sent:
        alert_changes(report["problems"], data_dir, save=True, known=report["known"])
    print(json.dumps({"status": "ok", "problems": len(report["problems"]), "new": len(new), "recovered": len(recovered), "sent": sent}))
    return 0


def backup_drill_cli(data_dir: Path, *, force: bool = False) -> int:
    from datetime import datetime, timezone
    import os

    from investment_agent.api.auth import OwnerContext
    from investment_agent.repositories.firestore import personal_repository_from_env
    from investment_agent.repositories.personal import RepositoryUnavailable
    from investment_agent.services.system_health import backup_drill
    try:
        repo, owner = personal_repository_from_env(), OwnerContext(os.environ["FIREBASE_OWNER_UID"], "owner", "scheduler")
    except (RepositoryUnavailable, KeyError):
        repo, owner = None, None
    out = backup_drill(Path(data_dir).parent / "backups", data_dir, now=datetime.now(timezone.utc), repo=repo, owner=owner, force=force)
    print(json.dumps({k: out[k] for k in ("status", "ok", "files", "error", "personal") if k in out}))  # counts only
    return 0 if out.get("ok", True) else 1


def _scheduled_telegram(data_dir: Path):
    """(send, repo, owner) when scheduled Telegram delivery is on, else None (nothing is read or sent)."""
    import os

    import httpx

    from investment_agent.api.auth import OwnerContext
    from investment_agent.notifications.telegram import TelegramSender
    from investment_agent.repositories.firestore import personal_repository_from_env
    from investment_agent.services.records import notification_settings
    from investment_agent.settings import Settings

    settings = Settings.from_env()
    repo = personal_repository_from_env()
    owner = OwnerContext(os.environ["FIREBASE_OWNER_UID"], "owner", "scheduler")
    chosen, _ = notification_settings(repo, owner)
    if not (settings.telegram_bot_token and chosen.enabled and chosen.scheduled_enabled and chosen.chat_id):
        return None
    sender = TelegramSender(settings.telegram_bot_token, client=httpx.Client())
    return _part_sender(sender, chosen.chat_id, data_dir), repo, owner


def _http_text(url: str) -> str:
    import httpx
    response = httpx.get(url, timeout=30, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
    response.raise_for_status()
    return response.text


def wealth_alerts_cli(data_dir: Path) -> int:
    """Việc tài chính hôm nay: the personal reminders of this run in one Telegram note; skipped (nothing personal is read) while
    scheduled delivery is off. Prints counts only, never the books."""
    from investment_agent.services import accumulation, contributions
    from investment_agent.services.deposit_alerts import deposit_alerts_run
    from investment_agent.services.deposit_book import book_quotes, read_book
    from investment_agent.services.equity_budget import budget_view
    from investment_agent.services.insurance_alerts import insurance_alerts_run
    from investment_agent.services.loan_alerts import loan_alerts_run, read_property_book
    from investment_agent.services.pyramid_alerts import pyramid_alerts_run
    from investment_agent.services.rental_alerts import read_rental_book, rental_alerts_run
    from investment_agent.services.wealth_alerts import wealth_alerts_run

    def body(send, repo, owner):
        from datetime import datetime, timezone

        from investment_agent.domain.pinned import CONFIG_DIR
        from investment_agent.services import year_end
        from investment_agent.services.allocation_plan import cell_remind_run
        from investment_agent.services.deposit_book import stored_market
        from investment_agent.services.financial_level import level_snapshot_run
        from investment_agent.services.index_zones import zone_remind_run
        from investment_agent.services.monthly_check import month_remind_run
        from investment_agent.services.plan_review import review_remind_run
        from investment_agent.services.portfolio_guard import fall_remind_run
        from investment_agent.services.portfolio_process import process_remind_run
        from investment_agent.services.risk_book import risk_remind_run
        today = _today()
        quotes, cache = book_quotes(data_dir), {}

        def pyramid():  # Tháp tài sản once for the run: the tower note, the month-end snapshot and Việc cuối năm all read it
            if "p" not in cache:
                cache["p"] = budget_view(repo, owner, quotes=quotes)[0].get("pyramid")
            return cache["p"]

        def year_end_part(s):
            if year_end.checklist_year(today) is None:
                return {"due": None, "sent": False}
            facts = year_end.gather_facts(repo, owner, data_dir=data_dir, config_dir=CONFIG_DIR, today=today, now=datetime.now(timezone.utc),
                                          quotes=quotes)
            return year_end.remind_run(repo, owner, today=today, send=s, request_id=_rid("year-end"), facts=facts)
        runs = [
            ("deposits", lambda s: deposit_alerts_run(data_dir, book=read_book(repo, owner)[0], send=s, today=today)),
            ("loans", lambda s: loan_alerts_run(data_dir, book=read_property_book(repo, owner), send=s, today=today)),
            ("insurance", lambda s: insurance_alerts_run(data_dir, book=read_property_book(repo, owner), send=s, today=today)),
            ("rental", lambda s: rental_alerts_run(data_dir, book=read_rental_book(repo, owner), send=s, today=today)),
            ("tower", lambda s: pyramid_alerts_run(data_dir, pyramid=pyramid(), send=s, today=today)),
            ("contribution", lambda s: contributions.remind_run(repo, owner, today=today, send=s, request_id=_rid("contribution"))),
            ("accumulation", lambda s: accumulation.remind_run(repo, owner, today=today, send=s, request_id=_rid("accumulation"))),
            ("snapshot", lambda s: year_end.snapshot_run(repo, owner, pyramid=pyramid(), today=today, request_id=_rid("snapshot"))),
            ("level", lambda s: level_snapshot_run(repo, owner, data_dir=data_dir, market=stored_market(data_dir), now=datetime.now(timezone.utc),
                                                   request_id=_rid("level"), send=s)),
            ("half_review", lambda s: review_remind_run(repo, owner, data_dir=data_dir, today=today, send=s, request_id=_rid("half-review"))),
            ("process", lambda s: process_remind_run(repo, owner, today=today, send=s, request_id=_rid("process"))),
            ("deploy_cell", lambda s: cell_remind_run(repo, owner, data_dir=data_dir, today=today, send=s, request_id=_rid("deploy-cell"))),
            ("index_zone", lambda s: zone_remind_run(repo, owner, data_dir=data_dir, send=s, request_id=_rid("index-zone"))),
            ("risk_book", lambda s: risk_remind_run(repo, owner, data_dir=data_dir, today=today, send=s, request_id=_rid("risk-book"))),
            ("account_fall", lambda s: fall_remind_run(repo, owner, data_dir=data_dir, today=today, send=s, request_id=_rid("account-fall"))),
            ("month_check", lambda s: month_remind_run(repo, owner, data_dir=data_dir, market=stored_market(data_dir), now=datetime.now(timezone.utc), send=s, request_id=_rid("month-check"))),
            ("year_end", year_end_part),
            ("goals", lambda s: year_end.goals_remind_run(repo, owner, today=today, send=s, request_id=_rid("goals"), data_dir=data_dir, quotes=quotes)),
        ]
        return wealth_alerts_run(runs, send=send, today=today)
    return _telegram_step(data_dir, body)


def weekly_inputs(data_dir: Path, *, ledger_events: list, held: set[str], alerts: list[dict], insider, today) -> dict:
    """What Bản tin tuần reads: stored session snapshots, closes, corporate events and the owner's records; insider(symbol) lists
    a held ticker's notices (VNDirect, cached a day)."""
    from datetime import timedelta

    from investment_agent.domain.time_weighted import performance
    from investment_agent.market.corporate_events import EventStore
    from investment_agent.market.series import SeriesStore
    from investment_agent.market.watchlist import load_watchlist

    store = SeriesStore(Path(data_dir) / "trend-sources")
    briefs = {}
    for path in sorted((Path(data_dir) / "brief").glob("*.json")):
        if (today - timedelta(days=21)).isoformat() <= path.stem <= today.isoformat():
            try:
                briefs[path.stem] = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
    closes = {s: [(t.date(), v) for t, v in store.read(f"{s}-1d")] for s in held}
    symbols = {e.security_id for e in ledger_events if getattr(e, "security_id", None)}
    priced = {s: {t.date(): v * 1000 for t, v in store.read(f"{s}-1d")} for s in symbols}  # thousand đồng to đồng, as Hiệu quả does
    series = performance(ledger_events, closes=priced, index={t.date(): v for t, v in store.read("VNINDEX-1d")}, today=today)["series"]
    watched = set(load_watchlist(Path(data_dir)).symbols) | held
    return {"series": series, "index": [(t.date(), v) for t, v in store.read("VNINDEX-1d")], "briefs": briefs, "closes": closes, "insider": {s: insider(s) for s in sorted(held)},
            "events": EventStore(Path(data_dir)).events(sorted(watched)), "alerts": alerts, "held": held, "watched": watched}


def weekly_brief_cli(data_dir: Path, calendar_path: Path, resend: bool = False, now=None) -> int:
    """Bản tin tuần on Saturday (or the first weekend run after), once per week; skipped while scheduled delivery is off. Without the
    week's calendar it stops, saying which (owner, 23/11/2026): counting every weekday made 01/01 a session missing its figures."""
    from datetime import datetime, timezone

    from investment_agent.market.insider_deals import InsiderStore, insider_deals
    from investment_agent.services.holdings_view import held_from_repo
    from investment_agent.services.price_alerts import read_alerts
    from investment_agent.services.records import LedgerBook, read_version
    from investment_agent.services.drawdown import held_costs
    from investment_agent.services.theses import position_shares, read_theses
    from investment_agent.services.attention import attention_items, weekly_todo
    from investment_agent.services.weekly_brief import VN, week_of, weekly_brief_run

    now = now or datetime.now(timezone.utc)
    if now.astimezone(VN).weekday() < 5:
        print(json.dumps({"status": "skipped", "reason": "weekday"}))
        return 0
    today = now.astimezone(VN).date()
    start, end = week_of(today)
    try:  # first, as the spec says: before the notification settings are read or Telegram is touched (review 23/11/2026 (3))
        cal = load_calendar(calendar_path)
    except (OSError, ValueError, KeyError) as exc:
        print(json.dumps(_not_configured(exc), ensure_ascii=False))
        return 2
    if not (cal.first <= start and end <= cal.last):  # the week outside the calendar: which week, and which year is missing
        years = sorted({d.year for d in (start, end) if not cal.first <= d <= cal.last})
        print(json.dumps({"status": "not_configured", "reason": "calendar_range", "message":
                          f"lịch giao dịch đang dùng không phủ tuần {start:%d/%m/%Y}–{end:%d/%m/%Y}: thiếu lịch HOSE {', '.join(map(str, years))}; "
                          "tạo từ thông báo của HOSE"}, ensure_ascii=False))
        return 2
    sessions = list(cal.sessions(start, end))
    telegram = _scheduled_telegram(data_dir)
    if telegram is None:
        print(json.dumps({"status": "skipped", "reason": "scheduled_delivery_off"}))
        return 0
    send, repo, owner = telegram

    def inputs():
        events = list(LedgerBook(read_version(repo, owner, "ledger_events", "main", None)).effective().events)
        store = InsiderStore(Path(data_dir))

        def insider(symbol):
            return insider_deals(store, symbol, get=_http_text, now=now)["deals"]
        got = weekly_inputs(data_dir, ledger_events=events, held=held_from_repo(repo, owner), alerts=read_alerts(repo, owner)[0],
                            insider=insider, today=today)
        from investment_agent.market.leading import MacroStore, load_indicators
        from investment_agent.services.receivable_signs import SIGNS, receivable_signs
        from investment_agent.market.watchlist import load_watchlist
        from investment_agent.services.manual_audit import audit_manual
        from investment_agent.services.source_alerts import macro_labels, source_view
        from investment_agent.services.thesis_auto import REPORT_SOURCE
        from investment_agent.services.thesis_model import coming_catalysts, read_models
        from investment_agent.services.weekly_brief import FUEL, NEXT_DAYS, fuel_periods, gold_week
        from investment_agent.market.us_calendar import upcoming as us_upcoming
        from investment_agent.services.us_week import us_week
        from investment_agent.brief.signals import week_signals
        from investment_agent.brief.snapshot import BriefStore
        rows = receivable_signs(Path(data_dir))
        store = MacroStore(Path(data_dir))
        monthly = {}
        for ind in load_indicators():  # monthly and quarterly figures only: a daily series would fill the note
            obs = store.read(ind["id"])
            if obs and ind.get("max_age_days", 0) >= 30:
                monthly[ind["id"]] = {"date": obs[-1]["date"], "value": obs[-1]["value"], "label": ind["label"], "unit": ind["unit"]}
        groups: dict[str, dict] = {}
        for f in source_view(Path(data_dir), labels=macro_labels())["failing"]:
            g = groups.setdefault(f["source"], {"source": f["source"], "labels": [], "fails": 0})
            g["labels"].append(f["label"])
            g["fails"] = max(g["fails"], f["fails"])
        return {**got, "sessions": sessions, "theses": read_theses(repo, owner)[0], "costs": held_costs(repo, owner),
                "shares": position_shares(repo, owner), "todo": weekly_todo(attention_items(repo, owner, Path(data_dir), now=now)),
                "signs": {"before": None, "now": {r["symbol"]: sorted(k for k, v in r["signs"].items() if v) for r in rows}, "titles": dict(SIGNS)},
                "macro": {"before": None, "now": monthly}, "sources": list(groups.values()),
                "manual": audit_manual(Path(data_dir), load_indicators()),
                "catalysts": [c for c in coming_catalysts(read_models(repo, owner)[0], Path(data_dir), load_watchlist(Path(data_dir)).symbols,
                                                          today=today, days=NEXT_DAYS)
                              if c["on"] and (not c["auto"] or c["source"] == REPORT_SOURCE)],
                "us_events": us_upcoming(Path(data_dir), today=today, days=NEXT_DAYS),
                "us_chain": us_week(Path(data_dir), today=today),
                "fuel": fuel_periods(Path(data_dir), [i for i in load_indicators() if i["id"] in FUEL], today=today),
                "gold": gold_week(Path(data_dir), today=today),
                "week_signals": week_signals([BriefStore(Path(data_dir)).read(d) or {} for d in sessions])}
    print(json.dumps(weekly_brief_run(data_dir, inputs=inputs, send=send, now=now, resend=resend)))
    return 0


def war_news_cli(data_dir: Path, *, get=None, telegram=None, now=None) -> int:
    """Nhắc chiến sự. Delivery settings are read only when there is a note to send; exit 1 when fewer than two papers answered."""
    from datetime import datetime, timezone

    import httpx

    from investment_agent.services.war_alerts import check_war_news

    def send(text: str) -> bool | None:
        chosen = (telegram or _scheduled_telegram)(data_dir)
        return None if chosen is None else bool(chosen[0](text))
    with httpx.Client(timeout=20, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0 (compatible; RSS reader)"}) as client:
        out = check_war_news(data_dir, get=get or (lambda url: client.get(url).raise_for_status().text), send=send, now=now or datetime.now(timezone.utc))
    print(json.dumps(out))
    return 0 if out["status"] == "ok" else 1


def market_moves_cli(data_dir: Path, *, get=None, telegram=None, now=None) -> int:
    """Nhắc khi giá dầu, vàng biến động mạnh. Delivery settings are read only when there is a note to send; exit 1 once a source is silent two hours."""
    from datetime import datetime, timezone

    import httpx

    from investment_agent.services.market_moves import check_market_moves

    def send(text: str) -> bool | None:
        chosen = (telegram or _scheduled_telegram)(data_dir)
        return None if chosen is None else bool(chosen[0](text))

    def fetch(url: str) -> str:
        response = httpx.get(url, timeout=20, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
        response.raise_for_status()
        return response.text
    out = check_market_moves(data_dir, get=get or fetch, send=send, now=now or datetime.now(timezone.utc))
    print(json.dumps(out))
    return 0 if out["status"] == "ok" else 1


def price_alerts_cli(data_dir: Path, now=None) -> int:
    """Cảnh báo giá during the session (every few minutes from the Windows schedule): one board read for the symbols with an armed
    alert, then one Telegram note for the levels crossed. Outside the session, or with nothing armed, no source is called."""
    import uuid
    from datetime import datetime, timezone
    from decimal import Decimal

    from investment_agent.market.live_board import INDICES, build_board, in_session
    from investment_agent.services.price_alerts import check_alerts, read_alerts

    now = now or datetime.now(timezone.utc)
    if not in_session(now):
        print(json.dumps({"status": "skipped", "reason": "outside_session"}))
        return 0
    telegram = _scheduled_telegram(data_dir)
    if telegram is None:
        print(json.dumps({"status": "skipped", "reason": "scheduled_delivery_off"}))
        return 0
    send, repo, owner = telegram
    wanted = {a["symbol"] for a in read_alerts(repo, owner)[0] if a["triggered_at"] is None}
    if not wanted:
        print(json.dumps({"status": "ok", "triggered": 0, "sent": False, "armed": 0}))
        return 0
    from investment_agent.api.routes.trend import _source
    source = _source()
    stocks = sorted(wanted - set(INDICES))
    board = build_board(stocks, board=source.board if stocks else (lambda s: []),
                        index_minutes=lambda i: source.index_minutes(i) if i in wanted else [], now=now)
    prices = {r["symbol"]: Decimal(r["price"]) for r in board["rows"] if r["price"] is not None}
    out = check_alerts(repo, owner, prices=prices, send=send, now=now, request_id=f"price-alerts-{uuid.uuid4().hex[:16]}")
    print(json.dumps({**out, "armed": len(wanted), "errors": board["errors"]}, ensure_ascii=False))
    return 0


def screen_check_cli(data_dir: Path, calendar_path: Path, now=None) -> int:
    """Bộ lọc tín hiệu after the close: one Telegram note for tickers new to the owner's notifying screens. With scheduled delivery
    off, or no screen set to notify, the matches are still recorded (no note), so turning either on later starts from them."""
    from datetime import datetime, timezone

    from investment_agent.market.prices import PriceStore
    from investment_agent.market.view import EmptyMarket, StoreMarket
    from investment_agent.services.holdings_view import held_from_repo
    from investment_agent.services.screener import gather_rows, read_screens, screen_check_run
    from investment_agent.services.weekly_brief import VN

    now = now or datetime.now(timezone.utc)
    telegram = _scheduled_telegram(data_dir)
    if telegram is None:
        import os

        from investment_agent.api.auth import OwnerContext
        from investment_agent.repositories.firestore import personal_repository_from_env
        send, repo, owner = None, personal_repository_from_env(), OwnerContext(os.environ["FIREBASE_OWNER_UID"], "owner", "scheduler")
    else:
        send, repo, owner = telegram
    if not any(s.get("notify") for s in read_screens(repo, owner)[0]):  # nothing to read: clear the record so a later switch-on is a baseline
        print(json.dumps(screen_check_run(repo, owner, data_dir, rows=[], send=None, now=now)))
        return 0
    today = now.astimezone(VN).date()
    market = StoreMarket(PriceStore(data_dir), load_calendar(calendar_path), today=lambda: today) if (data_dir / "prices").exists() else EmptyMarket()
    rows = gather_rows(data_dir, repo, owner, held=held_from_repo(repo, owner), today=today, market=market)
    print(json.dumps(screen_check_run(repo, owner, data_dir, rows=rows, send=send, now=now)))
    return 0


def thesis_check_cli(data_dir: Path, calendar_path: Path, scope: str, now=None) -> int:
    """Luận điểm đầu tư: "price" every few minutes in the session (loss against cost, one board read for those tickers), "data" after
    the close (every condition, on stored data). With scheduled Telegram delivery off it records states and closes theses without
    sending."""
    from datetime import datetime, timezone

    from investment_agent.market.live_board import in_session

    now = now or datetime.now(timezone.utc)
    if scope == "price" and not in_session(now):
        print(json.dumps({"status": "skipped", "reason": "outside_session"}))
        return 0
    telegram = _scheduled_telegram(data_dir)
    if telegram is None:  # still record states and close sold tickers' theses; nothing is sent, so notes stay due for later
        send, (repo, owner) = None, _scheduler_owner()
    else:
        send, repo, owner = telegram
    print(json.dumps(_thesis_run(data_dir, calendar_path, scope, repo, owner, send=send, now=now), ensure_ascii=False))
    return 0


def portfolio_alerts_cli(data_dir: Path, calendar_path: Path, now=None) -> int:
    """Danh mục hôm nay (owner, 21/11/2026): Kế hoạch giải ngân, giao dịch nội bộ mới, Kế hoạch sụt giảm, Lãi đã trả lại thị trường (with
    Mục tiêu đã đủ tiền, 24/11/2026) and Luận điểm đầu tư (all
    conditions, stored data) in one Telegram note. While scheduled delivery is off the price history is still filled and the theses'
    states still recorded, nothing is sent, as before. Prints counts only."""
    import uuid
    from datetime import datetime, timezone

    from investment_agent.market.audit_opinions import restatement_note_run
    from investment_agent.market.statement_revisions import revisions_note_run
    from investment_agent.services.buy_plan import check_plan
    from investment_agent.services.giveback import giveback_run
    from investment_agent.services.holdings_view import held_from_repo
    from investment_agent.services.insider_alerts import insider_alerts_run
    from investment_agent.services.wealth_alerts import combined_run
    from investment_agent.services.weekly_brief import VN

    now = now or datetime.now(timezone.utc)
    today = now.astimezone(VN).date()
    telegram = _scheduled_telegram(data_dir)
    if telegram is None:
        repo, owner = _scheduler_owner()
        out = {"drawdown": _drawdown_run(data_dir, repo, owner, send=lambda text: False),
               "thesis": _thesis_run(data_dir, calendar_path, "data", repo, owner, send=None, now=now)}
        print(json.dumps({"status": "skipped", "reason": "scheduled_delivery_off", "runs": out}, ensure_ascii=False))
        return 0
    send, repo, owner = telegram
    runs = [
        ("buy_plan", lambda s: check_plan(repo, owner, data_dir, send=s, today=today, request_id=f"buy-plan-{uuid.uuid4().hex[:16]}")),
        ("insider", lambda s: insider_alerts_run(data_dir, held=held_from_repo(repo, owner), get=_http_text, send=s, now=now)),
        ("drawdown", lambda s: _drawdown_run(data_dir, repo, owner, send=s)),
        ("giveback", lambda s: giveback_run(repo, owner, data_dir, send=s, today=today, request_id=f"giveback-{uuid.uuid4().hex[:16]}")),
        ("thesis", lambda s: _thesis_run(data_dir, calendar_path, "data", repo, owner, send=s, now=now)),
        ("revisions", lambda s: revisions_note_run(data_dir, held=held_from_repo(repo, owner), send=s, today=today)),
        # Báo bảng điều chỉnh (owner, 21/12/2026): a held ticker's restated statements with an adjustment table read
        ("restatement_tables", lambda s: restatement_note_run(data_dir, held=held_from_repo(repo, owner), send=s)),
    ]
    print(json.dumps(combined_run(runs, send=send, today=today, title="Danh mục hôm nay"), ensure_ascii=False))
    return 0


def _scheduler_owner():
    """(repo, owner) for a scheduled step that records state even while scheduled delivery is off."""
    import os

    from investment_agent.api.auth import OwnerContext
    from investment_agent.repositories.firestore import personal_repository_from_env
    return personal_repository_from_env(), OwnerContext(os.environ["FIREBASE_OWNER_UID"], "owner", "scheduler")


def _thesis_run(data_dir: Path, calendar_path: Path, scope: str, repo, owner, *, send, now) -> dict:
    """Luận điểm đầu tư for one scope; send None records states without sending (notes stay due)."""
    import uuid
    from decimal import Decimal

    from investment_agent.domain.thesis import KINDS
    from investment_agent.market.live_board import build_board
    from investment_agent.services.holdings_view import held_from_repo
    from investment_agent.services.theses import gather, position_shares, read_theses, thesis_check_run
    from investment_agent.services.weekly_brief import VN
    today = now.astimezone(VN).date()
    held = held_from_repo(repo, owner)
    open_ = [t for t in read_theses(repo, owner)[0] if t["closed_on"] is None]
    symbols = sorted({t["symbol"] for t in open_ if t["symbol"] in held and (scope == "data" or any(KINDS[c["kind"]][2] == "price" for c in t["conditions"]))})
    live, errors, market, insider = {}, [], None, None
    if symbols and scope == "price":
        from investment_agent.api.routes.trend import _source
        board = build_board(symbols, board=_source().board, index_minutes=lambda i: [], now=now)
        live = {r["symbol"]: Decimal(r["price"]) * 1000 for r in board["rows"] if r["price"] is not None and r["kind"] == "stock"}
        errors = board["errors"]
    if symbols and scope == "data":
        from investment_agent.market.insider_deals import InsiderStore, insider_deals
        from investment_agent.market.prices import PriceStore
        from investment_agent.market.view import EmptyMarket, StoreMarket
        market = StoreMarket(PriceStore(data_dir), load_calendar(calendar_path), today=lambda: today) if (data_dir / "prices").exists() else EmptyMarket()
        wanted = {t["symbol"] for t in open_ if any(c["kind"] == "insider_sell" for c in t["conditions"])}
        store = InsiderStore(Path(data_dir))
        insider = lambda s: insider_deals(store, s, get=_http_text, now=now) if s in wanted else None  # noqa: E731
    facts = gather(data_dir, repo, owner, symbols, scope=scope, today=today, market=market, live=live, insider=insider)
    own = None
    if symbols and send is not None:  # the owner's own record of holding on, shown only from five past times
        from investment_agent.domain.hindsight import lesson
        from investment_agent.services.hindsight import hindsight_for
        try:
            own = lesson(hindsight_for(repo, owner, data_dir, today=today)["breaks"])
        except Exception:  # an optional line: whatever fails here must not stop the check or its notes
            own = None
    out = thesis_check_run(repo, owner, data_dir, scope=scope, facts=facts, shares=position_shares(repo, owner), held=held, send=send, now=now,
                           today=today, request_id=f"thesis-check-{uuid.uuid4().hex[:16]}", lesson=(lambda t, c: own) if own else None)
    return {**out, "errors": errors}


def forecast_alerts_cli(data_dir: Path) -> int:
    """Sổ dự báo: one Telegram note for the forecasts newly settled (or past their day with no figures to settle them)."""
    from investment_agent.services.forecast_book import notify_settled
    return _telegram_step(data_dir, lambda send, repo, owner: notify_settled(repo, owner, Path(data_dir), send=send, today=_today(), request_id=_rid("forecasts")))


def journal_cli(data_dir: Path) -> int:
    """Remind the owner of what they wrote when a journalled ticker moved another threshold step (default 15%) from the recorded price."""
    from decimal import Decimal

    from investment_agent.market.series import SeriesStore
    from investment_agent.services.journal import read_journal, review_run
    from investment_agent.services.records import portfolio_settings

    def body(send, repo, owner):
        series, prices = SeriesStore(Path(data_dir) / "trend-sources"), {}
        for symbol in {e.symbol for e in read_journal(repo, owner)[0]}:
            if closes := series.read(f"{symbol}-1d"):  # last close, thousand đồng
                prices[symbol] = Decimal(str(closes[-1][1])) * 1000
        return review_run(repo, owner, prices=prices, threshold=portfolio_settings(repo, owner)[0].journal_review_threshold, send=send,
                          request_id=_rid("journal-review"))
    return _telegram_step(data_dir, body)


def events_cli(data_dir: Path) -> int:
    """Refresh watched tickers' corporate events (paced for Vnstock) and send the 5-day reminder once per event."""
    import os
    from datetime import datetime
    from zoneinfo import ZoneInfo

    import httpx

    from investment_agent.market.corporate_events import events_run, render_reminders
    from investment_agent.notifications.telegram import TelegramSender
    from investment_agent.settings import Settings

    now = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh"))
    settings = Settings.from_env()

    def notify(due):
        if not settings.telegram_bot_token:
            return False
        from investment_agent.api.auth import OwnerContext
        from investment_agent.repositories.firestore import personal_repository_from_env
        from investment_agent.services.holdings_view import held_from_repo
        from investment_agent.services.records import notification_settings
        repo = personal_repository_from_env()
        owner = OwnerContext(os.environ["FIREBASE_OWNER_UID"], "owner", "scheduler")
        chosen, _ = notification_settings(repo, owner)
        if not (chosen.enabled and chosen.scheduled_enabled and chosen.chat_id):
            return False
        try:
            held = held_from_repo(repo, owner)
        except Exception:
            held = set()
        sender = TelegramSender(settings.telegram_bot_token, client=httpx.Client())
        text = render_reminders(due, held=held, today=now.date())
        return _part_sender(sender, chosen.chat_id, data_dir)(text)

    from investment_agent.market.providers.vndirect_data import events as vndirect_events
    out = events_run(data_dir, fetch=lambda symbol: vndirect_events(symbol, today=now.date()), notify=notify, now=now)
    print(json.dumps(out, ensure_ascii=False))
    return 0


LISTING_MAX_AGE_DAYS = 1


def brief_snapshot_cli(data_dir: Path, calendar_path: Path, *, listing=None, board=None, http_get=None, now=None) -> int:
    """Builds data/brief/<latest session>.json; prints which sections are ok. Each source failing only blanks its section."""
    from datetime import datetime, timedelta, timezone

    from investment_agent.brief.snapshot import BriefStore, build_snapshot, latest_session
    from investment_agent.jobs.schedule import _previous_session
    from investment_agent.market.providers import vndirect_data as vd
    from investment_agent.market.series import SeriesStore

    try:
        cal = load_calendar(calendar_path)
    except (OSError, ValueError, KeyError) as exc:
        print(json.dumps(_not_configured(exc), ensure_ascii=False))
        return 2
    now = now or datetime.now(timezone.utc)
    session = latest_session(now, cal)
    if session is None:
        print(json.dumps({"status": "no_session"}))
        return 0
    if listing is None or board is None or http_get is None:
        import httpx

        client = httpx.Client(follow_redirects=True, timeout=httpx.Timeout(30, connect=10), headers={"User-Agent": USER_AGENT})

        def fetch(url: str) -> str:
            response = client.get(url)
            response.raise_for_status()
            return response.text
        cache_path = data_dir / "hose-listing.json"

        def vndirect_listing():  # sector names the brief already shows are kept
            try:
                known = json.loads(cache_path.read_text(encoding="utf-8"))["listing"]["icb_names"]
            except (OSError, ValueError, KeyError, TypeError):
                known = {}
            return vd.hose_listing(known_names=known)
        listing = listing or vndirect_listing
        board = board or (lambda symbols: vd.price_board(symbols, today=session))
        from investment_agent.market.fred import with_fred
        http_get = http_get or with_fred(fetch)
    cache = data_dir / "hose-listing.json"

    def cached_listing():
        kept = {}
        try:
            saved = json.loads(cache.read_text(encoding="utf-8"))
            kept = dict(saved["listing"])
            if now - datetime.fromisoformat(saved["at"]) < timedelta(days=LISTING_MAX_AGE_DAYS) and {"icb4_codes", "icb4_names", "icb3_names", "joined"} <= kept.keys():  # level 4 since 27/11/2026, its names 28/11/2026, joined 01/01/2027
                return kept
        except (OSError, ValueError, KeyError, TypeError):
            pass
        try:
            fresh = listing()
            if not fresh["symbols"]:
                raise ValueError("empty_listing")
        except Exception:  # noqa: BLE001 - a failing source keeps the stored listing; the next run asks again
            if kept.get("symbols"):
                return kept
            raise
        # a level VNDirect did not give this once stays as stored; a ticker that left HOSE since it joined keeps its day, as the price stores keep its closes
        fresh = {**kept, **fresh, "joined": {**(kept.get("joined") or {}), **(fresh.get("joined") or {})}}
        cache.write_text(json.dumps({"at": now.isoformat(), "listing": fresh}, ensure_ascii=False), encoding="utf-8")
        return fresh

    series = SeriesStore(data_dir / "trend-sources")
    earlier = list(cal.sessions(max(cal.first, session - timedelta(days=120)), session - timedelta(days=1)))[-60:]

    def index_bars():  # VN-Index daily bars from the price store (market-sync --index, KBS); public data
        from investment_agent.market.prices import PriceStore
        return {day: {"high": bar.high, "low": bar.low, "close": bar.close, "volume": bar.volume}
                for day, (bar, _) in PriceStore(data_dir).latest("VNINDEX").items()}
    snap = build_snapshot(session_date=session, previous_session=_previous_session(cal, session), now=now, listing=cached_listing,
                          board=board, series=lambda index_id: series.read(f"{index_id}-1d"), hose_get=http_get, rss_get=http_get,
                          store=BriefStore(data_dir), earlier=earlier, index_bars=index_bars,
                          shares=lambda symbols: _vd_shares(symbols, http_get), vn30_weights=lambda: _vn30_weights(Path(data_dir), session),
                          asia=lambda: _asia(Path(data_dir), now, http_get), us=lambda: _us(Path(data_dir), now),
                          proprietary=lambda day: vd.proprietary_trading(day, http_get))
    print(json.dumps({"status": "ok", "session": session.isoformat(),
                      "sections": {k: v["status"] for k, v in snap.items() if isinstance(v, dict) and "status" in v}}, ensure_ascii=False))
    return 0


USER_AGENT = "investment-agent/0.1 (personal use)"
MAX_PDF_BYTES = 40 * 1024 * 1024
MAX_PDF_SECONDS = 180


def _insight_notifier(data_dir: Path, calendar_path: Path, settings, client, now):
    """notify(store) for insights_run, or None when Telegram or the personal store is not configured.

    Ticker linking (watchlist, Định giá verdicts, holdings) happens here, locally, after the model call.
    """
    import os
    from datetime import timedelta
    from zoneinfo import ZoneInfo

    from investment_agent.api.auth import OwnerContext
    from investment_agent.insights.pipeline import FIRST_WINDOW_DAYS as WINDOW_DAYS
    from investment_agent.insights.summary import link, linking_sectors, summarise
    from investment_agent.insights.telegram import render_insight, send_new
    from investment_agent.market.watchlist import load_watchlist
    from investment_agent.market.prices import PriceStore
    from investment_agent.market.sectors import load_sectors
    from investment_agent.market.view import EmptyMarket, StoreMarket
    from investment_agent.notifications.telegram import TelegramSender
    from investment_agent.repositories.firestore import personal_repository_from_env
    from investment_agent.repositories.personal import RepositoryUnavailable
    from investment_agent.services.holdings_view import fair_value_board, held_from_repo
    from investment_agent.services.records import notification_settings

    if not settings.telegram_bot_token:
        return None
    try:
        repo = personal_repository_from_env()
        owner = OwnerContext(os.environ["FIREBASE_OWNER_UID"], "owner", "scheduler")
        notify_settings, _ = notification_settings(repo, owner)
    except (OSError, ValueError, KeyError, RepositoryUnavailable):
        return None
    today = now.astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).date()
    try:
        market = StoreMarket(PriceStore(data_dir), load_calendar(calendar_path), today=lambda: today) if (data_dir / "prices").exists() else EmptyMarket()
        held = held_from_repo(repo, owner)
        rows = fair_value_board(data_dir, market, repo, owner, held=held, today=today)["rows"]
    except Exception:  # message still goes out, without verdicts
        held, rows = set(), []
    sectors = linking_sectors(load_sectors(data_dir)[0], watched=set(load_watchlist(data_dir).symbols), held=held)
    render = lambda record: render_insight(record, link(summarise([record]), sectors=sectors, valuation_rows=rows, held=held)["sectors"])
    sender = TelegramSender(settings.telegram_bot_token, client=client)
    since = (today - timedelta(days=WINDOW_DAYS)).isoformat()
    return lambda store: send_new(store, sender, notify_settings, render, since=since)


def insights_cli(data_dir: Path, calendar_path: Path, *, min_hours: float = 6) -> int:
    """Prints a JSON summary without secrets or report contents."""
    import time
    from datetime import datetime, timezone

    import httpx

    from investment_agent.ai.budget import SpendLedger
    from investment_agent.ai.catalog import load_catalog
    from investment_agent.ai.openrouter import OpenRouterGateway, load_ai_policy
    from investment_agent.domain.pinned import CONFIG_DIR
    from investment_agent.insights.download import fetch_pdf
    from investment_agent.insights.pdf import extract_pages
    from investment_agent.insights.run import discover_sources, due, insights_run, record_status
    from investment_agent.insights.store import InsightStore
    from investment_agent.settings import Settings

    now = datetime.now(timezone.utc)
    if not due(data_dir, now=now, min_hours=min_hours):
        print(json.dumps({"status": "skipped", "reason": "recent_run"}))
        return 0
    client = httpx.Client(follow_redirects=True, timeout=httpx.Timeout(60, connect=15), headers={"User-Agent": USER_AGENT})

    def get(url: str) -> str:
        time.sleep(1)  # polite pacing between page fetches
        response = client.get(url)
        response.raise_for_status()
        return response.text

    def download(url: str) -> bytes:
        return fetch_pdf(client, url, max_bytes=MAX_PDF_BYTES, max_seconds=MAX_PDF_SECONDS)

    store = InsightStore(data_dir / "insights")

    source_errors: dict[str, str] = {}

    def discover(since):
        return discover_sources(get, store, since=since, errors=source_errors)

    settings = Settings.from_env()
    gateway = None
    if settings.openrouter_api_key:
        try:
            catalog = load_catalog(data_dir / "ai" / "catalog.json", get, now=now)
        except Exception:
            out = {"status": "stopped:catalog_unavailable", "processed": []}
            record_status(data_dir, now=now, out=out)
            print(json.dumps(out))
            return 1
        gateway = OpenRouterGateway(settings, load_ai_policy(CONFIG_DIR / "ai-policy.json"), catalog,
                                    SpendLedger(data_dir / "ai" / "spend.sqlite"), client=httpx.Client())
    out = insights_run(data_dir, ssi_get=get, discover=discover, download=download, pages=extract_pages, gateway=gateway,
                       notify=_insight_notifier(data_dir, calendar_path, settings, httpx.Client(), now), now=now, sleep=time.sleep)
    if source_errors:
        out["source_errors"] = source_errors
        record_status(data_dir, now=now, out=out)
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    import sys
    from investment_agent import net_retry
    net_retry.install(" ".join(["cli", *sys.argv[1:2]]))  # the command only: its arguments may name tickers
    raise SystemExit(main())
