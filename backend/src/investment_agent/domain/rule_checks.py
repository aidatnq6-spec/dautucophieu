"""Kiểm chứng quy tắc kỹ thuật (owner, 27/12/2026; spec 2026-12-27): what followed each rule of the owner's course on HOSE prices.

A rule names the moments it speaks of (known on the day) and what the lesson expects: "better" or "worse" than usual. What follows is the
change over the next 20 and 60 sessions: for tickers, over VN-Index's own; for VN-Index, its own change.

- Tickers move together, so they are not counted one by one: sessions are cut into windows of h, and the rule's mean less the usual's mean of
  the same window is one observation. The usual is every ticker each GRID sessions. A two-sided 5% t-test on those differences.
- VN-Index's rules use history_stats.group_summary: independent windows against the rest.
- "yes": clearly different, the way the lesson says; "opposite": clearly the other way; "none": no clear difference; "few": too few windows.

Pure, public prices only. The past of these tickers, not a forecast; costs and dividends of the index are left out."""

from __future__ import annotations

import statistics
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from investment_agent.market.indicators import macd, rsi

from .breakouts import first_breaks
from .buy_check import BURST_BACK, BURST_BASE, BURST_MOST, BURST_RISE, BURST_VOLUME
from .elliott import complex_moments, correction_moments, diagonal_moments, dip_moments, elliott_moments, extension_moments
from .elliott_balance import balance_moments
from .donchian_candles import engulf_moments, week_edge
from .elliott_breaks import break_moments
from .elliott_channels import final_moments
from .elliott_frames import golden
from .elliott_gaps import gap_rules
from .elliott_macd import oscillator_moments
from .elliott_marks import mark_moments
from .elliott_patterns import pattern_rules
from .elliott_phase import phase_moments
from .elliott_rsi import momentum_moments
from .elliott_shapes import shape_moments
from .elliott_strength import strength_moments
from .history_stats import forward_returns, group_summary, t_needed
from .lesson_eight import distribution, loud, medium_term, retest_passed, size_thirds, strong_days
from .lesson_five import channel_moments, room_moments, turn_moments
from .lesson_six import breakout_moments, pace_moments
from .lesson_seven import hinge_moments, stacked, start_lost
from .lesson_nine import step_moments
from .lesson_intensity import intensity_moments
from .lesson_macd import channel_moments as donchian_moments
from .lesson_macd import macd_moments
from .lesson_patterns import pattern_moments
from .lesson_reversal import reversal_moments
from .lesson_rsi import rsi_moments
from .lesson_rsi_filter import filter_moments
from .market_breadth import DEEP, LOPSIDED, YEAR
from .moving_averages import crosses, sma, week_states, weeks
from .rsi_lines import agreement_moments
from .swings import swings

HORIZONS = (20, 60)
SPLIT = "2021-07-01"  # each rule is also measured before and from this day (owner, 30/12/2026)
SLIM = ("n", "windows", "gap", "verdict")  # what is kept of a period
GRID, WARM = 20, 120             # sessions between two samples of a lasting state; sessions a ticker needs before its first
MIN_VALUE = 10e9                 # đồng a session on average over 20: smaller tickers' prices move on very few orders
NEAR, SETTLED, REACH = 0.02, 5, 250   # within 2% of the last high or low, known for 5 sessions, at most 250 old
FAR, WEEKS = 0.15, GRID // 5     # above the 10-week average; weeks between two samples of a weekly state
MOVE, SHIFT = 0.03, 0.10         # price and volume of 20 sessions against the 20 before: smaller changes say nothing
RISE = 0.03                      # VN-Index over 20 sessions, as Độ rộng thị trường
MANY, SOME_BANKS = 150, 5         # tickers and banks with a price at both ends, before "most tickers" or "the banks" is said
LEFT, BACK, RETEST = 0.05, 0.02, 60   # a broken high is tested again once the price has been 5% over it and comes back within 2%, in 60 sessions
FLAT, FLAT_NEAR = 0.03, 0.05     # VN-Index has moved this little in 20 sessions, this near its high of a year
RSI_HIGH, RSI_LOW = 70, 30        # on the whole number the board of Xu hướng shows
RSI_OVER, RSI_UNDER = 80, 20      # the advanced course's ends
ENOUGH = 8                       # windows a test needs
CUTS = 20                        # starts the time is cut into windows from; a difference is clear when over half of them find it (owner, 30/12/2026)
COST = 0.002                     # of each change in or out, for following VN-Index's trend

RULES = (
    {"id": "burst_chase", "lesson": "Bài 01", "scope": "stocks", "expect": "worse", "text": "Mua đuổi ngay phiên bùng nổ (tăng từ 6%, khối lượng gấp đôi)"},
    {"id": "burst_half", "lesson": "Bài 01", "scope": "stocks", "expect": "better", "text": "Chờ giá về nửa cây nến bùng nổ rồi mua (trong 15 phiên)"},
    {"id": "burst_half_quiet", "lesson": "Bài 01", "scope": "stocks", "expect": "better", "text": "Như trên, ngày về có khối lượng dưới nửa phiên bùng nổ"},
    {"id": "index_weak_rise", "lesson": "Bài 01", "scope": "index", "expect": "worse", "text": "VN-Index tăng từ 3% trong 20 phiên mà đa số mã giảm"},
    {"id": "index_no_banks", "lesson": "Bài 01, 02", "scope": "index", "expect": "worse", "text": "VN-Index tăng từ 3% trong 20 phiên mà nhóm ngân hàng không tăng"},
    {"id": "dow_up", "lesson": "Bài 02", "scope": "stocks", "expect": "better", "text": "Cổ phiếu có đỉnh và đáy cao dần thì tăng tiếp"},
    {"id": "dow_down", "lesson": "Bài 02", "scope": "stocks", "expect": "worse", "text": "Cổ phiếu có đỉnh và đáy thấp dần thì giảm tiếp"},
    {"id": "index_dow_up", "lesson": "Bài 02", "scope": "index", "expect": "better", "text": "VN-Index có đỉnh và đáy cao dần thì tăng tiếp"},
    {"id": "index_dow_down", "lesson": "Bài 02", "scope": "index", "expect": "worse", "text": "VN-Index có đỉnh và đáy thấp dần thì giảm tiếp"},
    {"id": "old_low", "lesson": "Bài 02", "scope": "stocks", "expect": "better", "text": "Giá về sát đáy cũ (hỗ trợ) thì bật lên"},
    {"id": "old_high", "lesson": "Bài 02", "scope": "stocks", "expect": "worse", "text": "Giá lên sát đỉnh cũ (kháng cự) thì quay xuống"},
    {"id": "up_more", "lesson": "Bài 02", "scope": "stocks", "expect": "better", "text": "Giá tăng, khối lượng tăng (20 phiên): tốt"},
    {"id": "up_less", "lesson": "Bài 02", "scope": "stocks", "expect": "worse", "text": "Giá tăng, khối lượng giảm: cảnh báo tạo đỉnh"},
    {"id": "down_more", "lesson": "Bài 02", "scope": "stocks", "expect": "worse", "text": "Giá giảm, khối lượng tăng: còn giảm tiếp"},
    {"id": "down_less", "lesson": "Bài 02", "scope": "stocks", "expect": "better", "text": "Giá giảm, khối lượng giảm: điều chỉnh lành mạnh"},
    {"id": "ma20_above", "lesson": "Bài 03", "scope": "stocks", "expect": "better", "text": "Giá trên MA20 thì tăng tiếp"},
    {"id": "ma20_below", "lesson": "Bài 03", "scope": "stocks", "expect": "worse", "text": "Giá dưới MA20 thì giảm tiếp"},
    {"id": "ma50_above", "lesson": "Bài 03", "scope": "stocks", "expect": "better", "text": "Giá trên MA50 thì tăng tiếp"},
    {"id": "ma50_below", "lesson": "Bài 03", "scope": "stocks", "expect": "worse", "text": "Giá dưới MA50 thì giảm tiếp"},
    {"id": "ma200_above", "lesson": "Bài 03", "scope": "stocks", "expect": "better", "text": "Giá trên MA200 thì tăng tiếp"},
    {"id": "ma200_below", "lesson": "Bài 03", "scope": "stocks", "expect": "worse", "text": "Giá dưới MA200 thì giảm tiếp"},
    {"id": "week_up", "lesson": "Bài 03", "scope": "stocks", "expect": "better", "text": "Tuần xác nhận tăng (giá > MA6 > MA10) thì tăng tiếp"},
    {"id": "week_down", "lesson": "Bài 03", "scope": "stocks", "expect": "worse", "text": "Tuần xác nhận giảm (giá < MA6 < MA10) thì giảm tiếp"},
    {"id": "week_far", "lesson": "Bài 03", "scope": "stocks", "expect": "worse", "text": "Giá vượt MA10 tuần từ 15% thì quay về"},
    {"id": "golden", "lesson": "Bài 03", "scope": "stocks", "expect": "better", "text": "MA50 cắt lên MA200 thì vào chu kỳ tăng"},
    {"id": "death", "lesson": "Bài 03", "scope": "stocks", "expect": "worse", "text": "MA50 cắt xuống MA200 thì vào chu kỳ giảm"},
    {"id": "macd_pos_up", "lesson": "Bài 04", "scope": "stocks", "expect": "better", "text": "MACD dương, trên Signal: tăng rất mạnh (bài: thắng trên 80%)"},
    {"id": "macd_pos_down", "lesson": "Bài 04", "scope": "stocks", "expect": "worse", "text": "MACD dương, dưới Signal: giảm điều chỉnh"},
    {"id": "macd_neg_up", "lesson": "Bài 04", "scope": "stocks", "expect": "better", "text": "MACD âm, trên Signal: tăng hồi (bài: 50/50)"},
    {"id": "macd_neg_down", "lesson": "Bài 04", "scope": "stocks", "expect": "worse", "text": "MACD âm, dưới Signal: giảm rất mạnh"},
    {"id": "macd_ambush", "lesson": "Bài 04", "scope": "stocks", "expect": "better", "text": "Thập diện mai phục: MACD cắt lên lại Signal ở vùng dương (ngày)"},
    {"id": "macd_ambush_week", "lesson": "Bài 04", "scope": "stocks", "expect": "better", "text": "Thập diện mai phục trên khung tuần"},
    {"id": "high_closed", "lesson": "Bài 04", "scope": "stocks", "expect": "better", "text": "Giá đóng cửa vượt đỉnh cũ: phá vỡ thật"},
    {"id": "high_wick", "lesson": "Bài 04", "scope": "stocks", "expect": "worse", "text": "Chỉ râu nến vượt đỉnh cũ: phá vỡ giả"},
    {"id": "low_closed", "lesson": "Bài 04", "scope": "stocks", "expect": "worse", "text": "Giá đóng cửa dưới đáy cũ: thủng hỗ trợ"},
    {"id": "high_retest", "lesson": "Bài 04", "scope": "stocks", "expect": "better", "text": "Đỉnh cũ đã phá thành hỗ trợ khi giá quay về"},
    {"id": "ma20_lost_neg", "lesson": "Bài 04", "scope": "stocks", "expect": "worse", "text": "Thủng MA20 khi MACD âm: giảm thật"},
    {"id": "ma20_lost_pos", "lesson": "Bài 04", "scope": "stocks", "expect": "better", "text": "Thủng MA20 khi MACD dương: chỉ là nhiễu"},
    {"id": "room_narrow", "lesson": "Bài 05", "scope": "stocks", "expect": "worse", "text": "Đáy cũ và đỉnh cũ cách nhau dưới 15%: không đủ dư địa"},
    {"id": "low_near", "lesson": "Bài 05", "scope": "stocks", "expect": "worse", "text": "Giá trong 3% trên đáy cũ: vùng nguy hiểm, chưa nên mua"},
    {"id": "high_near", "lesson": "Bài 05", "scope": "stocks", "expect": "worse", "text": "Giá trong 3% dưới đỉnh cũ: vùng nguy hiểm, chưa nên mua"},
    {"id": "high_small", "lesson": "Bài 05", "scope": "stocks", "expect": "worse", "text": "Nến nhỏ dần khi tới đỉnh cũ: dễ đảo chiều"},
    {"id": "high_large", "lesson": "Bài 05", "scope": "stocks", "expect": "better", "text": "Nến lớn khi tới đỉnh cũ: dễ vượt"},
    {"id": "key_lost", "lesson": "Bài 05", "scope": "stocks", "expect": "worse", "text": "Ra khỏi kênh tuần và đóng cửa dưới Key Level: đảo chiều"},
    {"id": "key_held", "lesson": "Bài 05", "scope": "stocks", "expect": "better", "text": "Ra khỏi kênh tuần mà còn trên Key Level: đi ngang rồi tăng tiếp"},
    {"id": "short_high", "lesson": "Bài 05", "scope": "stocks", "expect": "worse", "text": "Hụt kênh tăng (đỉnh không tới cạnh trên): sau đó giảm mạnh"},
    {"id": "short_low", "lesson": "Bài 05", "scope": "stocks", "expect": "better", "text": "Hụt kênh giảm (đáy không tới cạnh dưới): sau đó tăng mạnh"},
    {"id": "third_leg", "lesson": "Bài 05", "scope": "stocks", "expect": "worse", "text": "Đỉnh cao dần lần thứ ba (đủ 3 nhịp): sắp đảo chiều"},
    {"id": "first_fall", "lesson": "Bài 06", "scope": "stocks", "expect": "worse", "text": "Mua ở nhịp rơi đầu tiên của điều chỉnh: quá sớm"},
    {"id": "break_line", "lesson": "Bài 06", "scope": "stocks", "expect": "better", "text": "Điểm vào 1: đóng cửa vượt cạnh trên kênh điều chỉnh"},
    {"id": "break_high", "lesson": "Bài 06", "scope": "stocks", "expect": "better", "text": "Điểm vào 2: đóng cửa vượt đỉnh gần nhất trong nhịp điều chỉnh"},
    {"id": "thrust", "lesson": "Bài 06", "scope": "stocks", "expect": "better", "text": "Kiếm Thrust: phá kênh ngày khi MACD tuần dương và MACD ngày cất lên"},
    {"id": "pace_fast", "lesson": "Bài 06", "scope": "stocks", "expect": "better", "text": "Nhóm 1/3 mã tăng nhanh nhất 60 phiên (thay cho góc trên 45°): tăng tiếp"},
    {"id": "pace_slow", "lesson": "Bài 06", "scope": "stocks", "expect": "worse", "text": "Nhóm 1/3 mã tăng chậm nhất 60 phiên (thay cho góc dưới 45°): nên bỏ qua"},
    {"id": "hinge_up", "lesson": "Bài 07", "scope": "stocks", "expect": "better", "text": "Đóng cửa tuần vượt lên khỏi nến bản lề: mua"},
    {"id": "hinge_down", "lesson": "Bài 07", "scope": "stocks", "expect": "worse", "text": "Đóng cửa tuần xuống dưới nến bản lề: bỏ"},
    {"id": "hinge_in", "lesson": "Bài 07", "scope": "stocks", "expect": "worse", "text": "Còn trong nến bản lề tuần đến tuần thứ 5: đứng ngoài"},
    {"id": "ma_order", "lesson": "Bài 07", "scope": "stocks", "expect": "better", "text": "Giá trên MA10, MA10 trên MA20 (ngày): tăng tiếp"},
    {"id": "start_lost", "lesson": "Bài 07", "scope": "stocks", "expect": "worse", "text": "Đóng cửa dưới đáy bắt đầu của chuỗi đáy cao dần: hết xu hướng tăng"},
    {"id": "break_line_neg", "lesson": "Bài 07", "scope": "stocks", "expect": "worse", "text": "Vượt cạnh trên kênh điều chỉnh khi MACD ngày còn âm: cấm mua"},
    {"id": "retest_passed", "lesson": "Bài 08", "scope": "stocks", "expect": "better", "text": "Wyckoff: thử lại đáy khối lượng thấp rồi đóng cửa vượt đỉnh hồi"},
    {"id": "high_loud", "lesson": "Bài 08", "scope": "stocks", "expect": "better", "text": "Đóng cửa vượt đỉnh cũ, khối lượng gấp từ 2 lần"},
    {"id": "large_high", "lesson": "Bài 08", "scope": "stocks", "expect": "better", "text": "Nhóm 1/3 mã giao dịch nhiều nhất (thay cho đầu ngành) vượt đỉnh cũ: mua"},
    {"id": "middle_high", "lesson": "Bài 08", "scope": "stocks", "expect": "worse", "text": "Nhóm 1/3 mã giao dịch vừa (thay cho mã trung bình) vượt đỉnh cũ: dễ hỏng"},
    {"id": "middle_low", "lesson": "Bài 08", "scope": "stocks", "expect": "better", "text": "Nhóm 1/3 mã giao dịch vừa về sát đáy cũ: mua ở hỗ trợ"},
    {"id": "month_filter", "lesson": "Bài 08", "scope": "stocks", "expect": "better", "text": "MACD tháng trên Signal, giá > MA50 > MA200: đạt chuẩn trung hạn"},
    {"id": "week_turn", "lesson": "Bài 08", "scope": "stocks", "expect": "better", "text": "MACD tuần cắt lên: mua nốt 70%"},
    {"id": "week_second", "lesson": "Bài 08", "scope": "stocks", "expect": "better", "text": "MACD tuần cắt lên từ nhịp thứ hai khi MACD tháng đang lên"},
    {"id": "strong_day", "lesson": "Bài 08", "scope": "stocks", "expect": "better", "text": "Phiên tăng từ 5%, khối lượng gấp từ 1,5 lần: mua 30%"},
    {"id": "distribution", "lesson": "Bài 08", "scope": "stocks", "expect": "worse", "text": "Hai nến phân phối trong 5 phiên: sắp đảo chiều"},
    {"id": "index_up_low", "lesson": "Bài 08", "scope": "index", "expect": "better", "text": "Số mã tăng gấp 4 lần số mã giảm khi VN-Index thấp hơn đỉnh một năm từ 15%"},
    {"id": "index_down_flat", "lesson": "Bài 08", "scope": "index", "expect": "worse", "text": "Số mã giảm gấp 4 lần số mã tăng khi VN-Index đi ngang gần đỉnh"},
    {"id": "steps_buy", "lesson": "Bài 09", "scope": "stocks", "expect": "better", "text": "Tuần tăng, MACD tuần dương, không sát đỉnh cũ: mua ngay"},
    {"id": "steps_dip", "lesson": "Bài 09", "scope": "stocks", "expect": "better", "text": "Tuần giảm, MACD tuần dương: chỉ là điều chỉnh, chờ mua"},
    {"id": "steps_sell", "lesson": "Bài 09", "scope": "stocks", "expect": "worse", "text": "Tuần giảm, MACD tuần âm: bán ngay"},
    {"id": "steps_bounce", "lesson": "Bài 09", "scope": "stocks", "expect": "worse", "text": "Tuần không giảm, MACD tuần âm: nhịp hồi để bán"},
    {"id": "signs_three", "lesson": "Bài 09", "scope": "stocks", "expect": "worse", "text": "Từ 3 trong 4 dấu hiệu xấu của Sáu bước trước khi mua"},
    {"id": "flat60", "lesson": "Bài 09", "scope": "stocks", "expect": "worse", "text": "Đi ngang 60 phiên (giữ dưới 10% quãng đường): đứng ngoài"},
    {"id": "clear_rise", "lesson": "Bài 09", "scope": "stocks", "expect": "better", "text": "Tăng rõ 60 phiên (giữ từ 25% quãng đường): đi theo"},
    {"id": "week_ma10_lost", "lesson": "Bài 09", "scope": "stocks", "expect": "worse", "text": "Đóng cửa tuần dưới MA10: xu hướng tăng kết thúc"},
    {"id": "week_ma10_wick", "lesson": "Bài 09", "scope": "stocks", "expect": "better", "text": "Chỉ râu tuần thủng MA10, đóng cửa vẫn trên: tăng tiếp"},
    {"id": "steep_rise", "lesson": "Bài 09", "scope": "stocks", "expect": "better", "text": "Tăng từ 30% trong 20 phiên (thay cho góc trên 60°): bám theo"},
    {"id": "steep_ma10_lost", "lesson": "Bài 09", "scope": "stocks", "expect": "worse", "text": "Sau đợt tăng dốc đó, đóng cửa dưới MA10 ngày: bán"},
    {"id": "old_support", "lesson": "Bài 09", "scope": "stocks", "expect": "better", "text": "Giảm từ 25% về ngưỡng cũ hơn một năm sau 3 đáy thấp dần: chờ mua"},
    # Not from the course (owner, 28/12/2026): the common reading of the RSI cells of Xu hướng.
    {"id": "rsi_high", "lesson": "Ngoài khóa", "scope": "stocks", "expect": "worse", "text": "RSI ngày từ 70 (quá mua): sắp quay xuống"},
    {"id": "rsi_low", "lesson": "Ngoài khóa", "scope": "stocks", "expect": "better", "text": "RSI ngày từ 30 trở xuống (quá bán): sắp bật lên"},
    {"id": "rsi_w40_turn", "lesson": "Cao cấp, Bài 01", "scope": "stocks", "expect": "better", "text": "Xu hướng tăng, RSI tuần lùi về quanh 40 rồi quay lên: tăng tiếp"},
    {"id": "rsi_d40_lost", "lesson": "Cao cấp, Bài 01", "scope": "stocks", "expect": "worse", "text": "Xu hướng tăng mà RSI ngày rơi xuống dưới 40: yếu đi"},
    {"id": "rsi_w40_lost", "lesson": "Cao cấp, Bài 01", "scope": "stocks", "expect": "worse", "text": "Xu hướng tăng mà RSI tuần rơi xuống dưới 40: yếu đi"},
    {"id": "rsi_w60_turn", "lesson": "Cao cấp, Bài 01", "scope": "stocks", "expect": "worse", "text": "Xu hướng giảm, RSI tuần hồi lên quanh 60 rồi quay xuống: giảm tiếp"},
    {"id": "rsi_over80", "lesson": "Cao cấp, Bài 01", "scope": "stocks", "expect": "worse", "text": "RSI ngày từ 80: dừng mua"},
    {"id": "rsi_under20", "lesson": "Cao cấp, Bài 01", "scope": "stocks", "expect": "better", "text": "RSI ngày từ 20 trở xuống: dừng bán"},
    {"id": "rsi_div", "lesson": "Cao cấp, Bài 01", "scope": "stocks", "expect": "worse", "text": "Phân kỳ: đỉnh giá cao hơn mà RSI ngày thấp hơn"},
    {"id": "rsi_div_broken", "lesson": "Cao cấp, Bài 01", "scope": "stocks", "expect": "worse", "text": "Có phân kỳ rồi đóng cửa thủng mốc Confirm"},
    {"id": "rsi_lows", "lesson": "Cao cấp, Bài 01", "scope": "stocks", "expect": "better", "text": "Ba đáy giá cao dần, RSI ngày ở các đáy cũng cao dần: tăng tiếp"},
    {"id": "macd_div_high", "lesson": "Cao cấp, Bài 02", "scope": "stocks", "expect": "worse", "text": "Phân kỳ MACD tuần: đỉnh giá cao hơn mà MACD thấp hơn"},
    {"id": "macd_div_high_lost", "lesson": "Cao cấp, Bài 02", "scope": "stocks", "expect": "worse", "text": "Có phân kỳ đỉnh trên MACD tuần rồi đóng cửa dưới mốc Confirm"},
    {"id": "macd_div_low", "lesson": "Cao cấp, Bài 02", "scope": "stocks", "expect": "better", "text": "Phân kỳ MACD tuần: đáy giá thấp hơn mà MACD cao hơn"},
    {"id": "macd_div_low_ok", "lesson": "Cao cấp, Bài 02", "scope": "stocks", "expect": "better", "text": "Có phân kỳ đáy trên MACD tuần rồi đóng cửa trên mốc Confirm"},
    {"id": "dc_narrow_up", "lesson": "Cao cấp, Bài 02", "scope": "stocks", "expect": "better", "text": "Đóng cửa tuần vượt kênh Donchian 20 tuần đang hẹp: tăng tiếp"},
    {"id": "dc_loud_up", "lesson": "Cao cấp, Bài 02", "scope": "stocks", "expect": "better", "text": "Đóng cửa tuần vượt kênh Donchian 20 tuần với khối lượng từ 1,5 lần: tăng tiếp"},
    {"id": "dc_hot", "lesson": "Cao cấp, Bài 02", "scope": "stocks", "expect": "worse", "text": "Vượt kênh Donchian 20 tuần lúc RSI ngày đã từ 70: không mua đuổi"},
    {"id": "dc_mid", "lesson": "Cao cấp, Bài 02", "scope": "stocks", "expect": "better", "text": "Xu hướng tăng, giá về đường giữa kênh Donchian 20 tuần: được đỡ"},
    {"id": "ti_week_up", "lesson": "Cao cấp, Bài 03", "scope": "stocks", "expect": "better", "text": "Tuần xếp đủ lớp: nến Heiken Ashi xanh > EMA6 > MA10 > MA30: tăng mạnh"},
    {"id": "ti_week_month", "lesson": "Cao cấp, Bài 03", "scope": "stocks", "expect": "better", "text": "Như trên, RSI tháng trên 60: tăng mượt hơn"},
    {"id": "ti_week_wave3", "lesson": "Cao cấp, Bài 03", "scope": "stocks", "expect": "better", "text": "Tuần: EMA6 và MA10 cùng lên trên MA30, nến xanh (sóng 3)"},
    {"id": "ti_week_down", "lesson": "Cao cấp, Bài 03", "scope": "stocks", "expect": "worse", "text": "Tuần xếp đủ lớp giảm: nến đỏ < EMA6 < MA10 < MA30: giảm mạnh"},
    {"id": "ti_day_wave1", "lesson": "Cao cấp, Bài 03", "scope": "stocks", "expect": "worse", "text": "Ngày: EMA6 cắt lên MA10 khi còn dưới MA30 (sóng 1): nên bỏ qua"},
    {"id": "ti_dip_near", "lesson": "Cao cấp, Bài 03", "scope": "stocks", "expect": "better", "text": "Nhịp chỉnh ngày chỉ chạm EMA6, MA10 rồi nến xanh lại: tăng tiếp"},
    {"id": "ti_dip_base", "lesson": "Cao cấp, Bài 03", "scope": "stocks", "expect": "better", "text": "Nhịp chỉnh ngày chạm MA30 rồi nến xanh lại: tăng tiếp"},
    {"id": "month_sto85", "lesson": "Cao cấp, Bài 03", "scope": "stocks", "expect": "worse", "text": "Stochastic tháng từ 85: hết dư địa tăng"},
    {"id": "rsi_d_mid", "lesson": "Cao cấp, Bài 04", "scope": "stocks", "expect": "worse", "text": "RSI ngày 40 đến 60: vùng tranh chấp, đứng ngoài"},
    {"id": "rsi_w_mid", "lesson": "Cao cấp, Bài 04", "scope": "stocks", "expect": "worse", "text": "RSI tuần 40 đến 60: vùng tranh chấp, đứng ngoài"},
    {"id": "rsi_d40_cross", "lesson": "Cao cấp, Bài 04", "scope": "stocks", "expect": "worse", "text": "RSI ngày xuống dưới 40, bất kể xu hướng: vào vùng giảm"},
    {"id": "rsi_w_macd_mid", "lesson": "Cao cấp, Bài 04", "scope": "stocks", "expect": "better", "text": "MACD tuần cắt xuống Signal khi RSI tuần 40 đến 60 (bài: nhiễu, chưa bán)"},
    {"id": "rsi_break_hot", "lesson": "Cao cấp, Bài 04", "scope": "stocks", "expect": "worse", "text": "Đóng cửa vượt đỉnh cũ lúc RSI ngày đã từ 70: không mua đuổi"},
    {"id": "rsi_break_cool", "lesson": "Cao cấp, Bài 04", "scope": "stocks", "expect": "better", "text": "Đóng cửa vượt đỉnh cũ lúc RSI ngày dưới 70: mua được"},
    {"id": "rsi_break_wait", "lesson": "Cao cấp, Bài 04", "scope": "stocks", "expect": "better", "text": "Vượt đỉnh cũ lúc RSI từ 70, chờ RSI nguội về dưới 60: điểm mua tốt hơn"},
    {"id": "rsi_break_weak", "lesson": "Cao cấp, Bài 04", "scope": "stocks", "expect": "worse", "text": "Xu hướng giảm, giá vượt đỉnh cũ mà RSI chưa vượt đỉnh của nó: bẫy tăng giá"},
    {"id": "double_high_lost", "lesson": "Cao cấp, Bài 05", "scope": "stocks", "expect": "worse", "text": "Hai đỉnh ngang nhau, giá đóng cửa dưới đáy giữa: đảo chiều giảm"},
    {"id": "double_high_passed", "lesson": "Cao cấp, Bài 05", "scope": "stocks", "expect": "better", "text": "Hai đỉnh ngang nhau, giá đóng cửa trên cả hai: tiếp diễn tăng"},
    {"id": "double_low_lost", "lesson": "Cao cấp, Bài 05", "scope": "stocks", "expect": "worse", "text": "Hai đáy ngang nhau, giá đóng cửa dưới cả hai: tiếp diễn giảm"},
    {"id": "double_low_passed", "lesson": "Cao cấp, Bài 05", "scope": "stocks", "expect": "better", "text": "Hai đáy ngang nhau, giá đóng cửa trên đỉnh giữa: đảo chiều tăng"},
    {"id": "shoulders_lost", "lesson": "Cao cấp, Bài 05", "scope": "stocks", "expect": "worse", "text": "Vai đầu vai, giá đóng cửa dưới đường cổ: đảo chiều giảm"},
    {"id": "shoulders_passed", "lesson": "Cao cấp, Bài 05", "scope": "stocks", "expect": "better", "text": "Vai đầu vai ngược, giá đóng cửa trên đường cổ: đảo chiều tăng"},
    {"id": "triangle_down", "lesson": "Cao cấp, Bài 05", "scope": "stocks", "expect": "worse", "text": "Tam giác, giá đóng cửa dưới đáy gần nhất: giảm"},
    {"id": "triangle_up", "lesson": "Cao cấp, Bài 05", "scope": "stocks", "expect": "better", "text": "Tam giác, giá đóng cửa trên đỉnh gần nhất: tăng"},
    {"id": "rsi_third", "lesson": "Cao cấp, Bài 05", "scope": "stocks", "expect": "worse", "text": "Phân kỳ RSI ba lần: ba đỉnh giá cao dần, đỉnh RSI thấp dần"},
    {"id": "early_lost", "lesson": "Cao cấp, Bài 05", "scope": "stocks", "expect": "worse", "text": "Xác nhận sớm: sau nhịp tăng từ 20%, thủng đáy nhỏ gần nhất"},
    {"id": "second_wave", "lesson": "Cao cấp, Bài 05", "scope": "stocks", "expect": "better", "text": "Nhịp lùi 0,5 đến 0,618 của nhịp tăng đầu tiên: chờ sóng 3"},
    {"id": "neck_split", "lesson": "Cao cấp, Bài 06", "scope": "stocks", "expect": "worse", "text": "Vai đầu vai có phân kỳ RSI và MACD ở đầu, thủng đường cổ: giảm"},
    {"id": "neck_mid", "lesson": "Cao cấp, Bài 06", "scope": "stocks", "expect": "worse", "text": "Vai đầu vai, thủng đường cổ lúc RSI ngày trên 30: mẫu hình thật, còn giảm"},
    {"id": "neck_cold", "lesson": "Cao cấp, Bài 06", "scope": "stocks", "expect": "better", "text": "Vai đầu vai, thủng đường cổ lúc RSI ngày từ 30 trở xuống: bẫy, giá bật lên"},
    {"id": "low_cold", "lesson": "Cao cấp, Bài 06", "scope": "stocks", "expect": "better", "text": "Đóng cửa dưới đáy cũ lúc RSI ngày từ 30 trở xuống: bẫy, giá bật lên"},
    {"id": "double_low_split", "lesson": "Cao cấp, Bài 06", "scope": "stocks", "expect": "better", "text": "Hai đáy ngang nhau có phân kỳ RSI và MACD, vượt đỉnh giữa: tăng"},
    {"id": "pattern_week_hot", "lesson": "Cao cấp, Bài 06", "scope": "stocks", "expect": "worse", "text": "Hai đáy hoặc vai đầu vai ngược xác nhận lúc RSI tuần từ 60: hẹp dư địa"},
    {"id": "week_split_ok", "lesson": "Cao cấp, Bài 06", "scope": "stocks", "expect": "better", "text": "Phân kỳ dương RSI tuần rồi đóng cửa vượt đỉnh giữa: hết chu kỳ giảm"},
    {"id": "week_turn_top", "lesson": "Cao cấp, Bài 06", "scope": "stocks", "expect": "worse", "text": "Nến đảo chiều tuần ở đỉnh, sau nhịp tăng từ 20%: đảo chiều giảm"},
    {"id": "week_turn_low", "lesson": "Cao cấp, Bài 06", "scope": "stocks", "expect": "better", "text": "Nến đảo chiều tuần ở đáy, sau nhịp giảm từ 20%: đảo chiều tăng"},
    {"id": "day_turn_top", "lesson": "Cao cấp, Bài 06", "scope": "stocks", "expect": "worse", "text": "Nến đảo chiều ngày ở đỉnh, sau nhịp tăng từ 20% (bài: xác suất thấp)"},
    {"id": "week_sto20", "lesson": "Cao cấp, Bài 06", "scope": "stocks", "expect": "better", "text": "Stochastic tuần từ 20 trở xuống: không nên bán"},
    {"id": "high_week_behind", "lesson": "Cao cấp, Bài 06", "scope": "stocks", "expect": "worse", "text": "Giá lên cao nhất 60 phiên mà MACD tuần dưới Signal: hết đà"},
    {"id": "ell_wave3", "lesson": "Elliott, Bài 01", "scope": "stocks", "expect": "better", "text": "Sau đáy mới có đáy cao hơn, đóng cửa vượt đỉnh sóng 1: vào sóng 3"},
    {"id": "ell_wave3_deep", "lesson": "Elliott, Bài 01", "scope": "stocks", "expect": "better", "text": "Vượt đỉnh sóng 1 sau khi sóng 2 giảm từ 70% sóng 1"},
    {"id": "ell_wave3_quiet", "lesson": "Elliott, Bài 01", "scope": "stocks", "expect": "better", "text": "Vượt đỉnh sóng 1, khối lượng sóng 2 thấp hơn sóng 1"},
    {"id": "ell_third_up", "lesson": "Elliott, Bài 01", "scope": "stocks", "expect": "better", "text": "Đỉnh thứ 3 và đáy thứ 3 cao dần: xác nhận xu hướng tăng"},
    {"id": "ell_third_down", "lesson": "Elliott, Bài 01", "scope": "stocks", "expect": "worse", "text": "Đỉnh thứ 3 và đáy thứ 3 thấp dần: xác nhận xu hướng giảm"},
    {"id": "ell_wave5", "lesson": "Elliott, Bài 01", "scope": "stocks", "expect": "worse", "text": "Vượt đỉnh sóng 3 sau sóng 4 đúng luật: sóng 5, chỉ mua nhẹ tay"},
    {"id": "ell_five", "lesson": "Elliott, Bài 01", "scope": "stocks", "expect": "worse", "text": "Đủ 5 sóng đúng 3 nguyên tắc, giá rời đỉnh 10%: đảo chiều giảm"},
    {"id": "ell_five_quiet", "lesson": "Elliott, Bài 01", "scope": "stocks", "expect": "worse", "text": "Đủ 5 sóng, khối lượng sóng 5 thấp hơn sóng 3: đảo chiều giảm"},
    {"id": "ell_bounce_quiet", "lesson": "Elliott, Bài 01", "scope": "stocks", "expect": "worse", "text": "Hồi lên đỉnh thấp hơn với khối lượng thấp hơn nhịp giảm: bẫy tăng giá"},
    {"id": "ell_diag", "lesson": "Elliott, Bài 02", "scope": "stocks", "expect": "worse", "text": "Sóng chéo tăng xong, giá rời đỉnh 10%: hết đà, giảm sâu"},
    {"id": "ell_diag_narrow", "lesson": "Elliott, Bài 02", "scope": "stocks", "expect": "worse", "text": "Sóng chéo tăng thu hẹp (sóng 1 > 3 > 5) xong: giảm sâu"},
    {"id": "ell_diag_wide", "lesson": "Elliott, Bài 02", "scope": "stocks", "expect": "worse", "text": "Sóng chéo tăng mở rộng (sóng 1 < 3 < 5) xong: giảm sâu"},
    {"id": "ell_diag_line", "lesson": "Elliott, Bài 02", "scope": "stocks", "expect": "worse", "text": "Sóng chéo tăng xong, đóng cửa dưới đường nối đáy 2 và 4"},
    {"id": "ell_diag_fall", "lesson": "Elliott, Bài 02", "scope": "stocks", "expect": "better", "text": "Sóng chéo giảm xong, giá rời đáy 10%: đảo chiều tăng"},
    {"id": "ell_flat", "lesson": "Elliott, Bài 03", "scope": "stocks", "expect": "better", "text": "Flat tiêu chuẩn trong nhịp tăng vừa xong: tăng tiếp"},
    {"id": "ell_flat_run", "lesson": "Elliott, Bài 03", "scope": "stocks", "expect": "better", "text": "Flat chạy đà trong nhịp tăng vừa xong: lực mua áp đảo"},
    {"id": "ell_flat_wide", "lesson": "Elliott, Bài 03", "scope": "stocks", "expect": "better", "text": "Flat mở rộng trong nhịp tăng vừa xong: tăng tiếp"},
    {"id": "ell_zigzag", "lesson": "Elliott, Bài 03", "scope": "stocks", "expect": "better", "text": "Zigzag trong nhịp tăng vừa xong: tăng tiếp"},
    {"id": "ell_tri_line", "lesson": "Elliott, Bài 03", "scope": "stocks", "expect": "better", "text": "Tam giác thu hẹp, điểm vào 1: đóng cửa trên đường B-D"},
    {"id": "ell_tri_top", "lesson": "Elliott, Bài 03", "scope": "stocks", "expect": "better", "text": "Tam giác thu hẹp, điểm vào 2: đóng cửa trên điểm D"},
    {"id": "ell_wxy", "lesson": "Elliott, Bài 04", "scope": "stocks", "expect": "better", "text": "Nhịp chỉnh kép W-X-Y trong nhịp tăng vừa xong: tăng tiếp"},
    {"id": "ell_time", "lesson": "Elliott, Bài 04", "scope": "stocks", "expect": "better", "text": "Sóng Y dài 1,618 lần sóng W trừ sóng X (tính bằng phiên), giá chưa bật lên: sắp tạo đáy"},
    {"id": "ell_tri_dry", "lesson": "Elliott, Bài 04", "scope": "stocks", "expect": "better", "text": "Tam giác thu hẹp cạn khối lượng, đóng cửa trên đường B-D"},
    {"id": "ell_five_lost", "lesson": "Elliott, Bài 04", "scope": "stocks", "expect": "worse", "text": "5 sóng tăng đúng 3 nguyên tắc rồi đóng cửa dưới điểm đầu sóng 1: vẫn là nhịp chỉnh, giảm tiếp"},
    {"id": "ell_fall_lost", "lesson": "Elliott, Bài 04", "scope": "stocks", "expect": "better", "text": "5 sóng giảm rồi đóng cửa trên điểm đầu sóng 1 (xét ngược chiều của bài)"},
    {"id": "ell_dip_long", "lesson": "Elliott, Bài 06", "scope": "stocks", "expect": "better", "text": "Đang lùi lâu bằng hoặc hơn nhịp tăng trước, chưa lùi hết: nhịp chỉnh đủ thời gian"},
    {"id": "ell_dip_done", "lesson": "Elliott, Bài 06", "scope": "stocks", "expect": "better", "text": "Nhịp lùi vừa xong, dài bằng hoặc hơn nhịp tăng trước: nhịp chỉnh đủ thời gian"},
    {"id": "ell_few_down", "lesson": "Elliott, Bài 07", "scope": "stocks", "expect": "better", "text": "Tăng từ 10% trong 20 phiên mà phiên giảm ít và nhỏ: sóng mở rộng, tăng tiếp"},
    {"id": "ell_few_up", "lesson": "Elliott, Bài 07", "scope": "stocks", "expect": "worse", "text": "Giảm từ 10% trong 20 phiên mà phiên tăng ít và nhỏ: sóng mở rộng, giảm tiếp"},
    {"id": "ell_channel_loud", "lesson": "Elliott, Bài 07", "scope": "stocks", "expect": "better", "text": "Đóng cửa vượt kênh 0-2 với khối lượng từ 1,5 lần: sóng 3 mở rộng"},
    {"id": "ell_wave5_loud", "lesson": "Elliott, Bài 07", "scope": "stocks", "expect": "better", "text": "Vượt đỉnh sóng 3 với khối lượng lớn hơn mọi phiên của sóng 3: sóng 5 mở rộng"},
    {"id": "ell_mark_138", "lesson": "Elliott, Bài 08", "scope": "stocks", "expect": "worse", "text": "Nhịp tăng sau một nhịp lùi chạm 1,382 lần nhịp lùi: hay đảo chiều nhất"},
    {"id": "ell_mark_2", "lesson": "Elliott, Bài 08", "scope": "stocks", "expect": "worse", "text": "Nhịp tăng sau một nhịp lùi chạm 2 lần nhịp lùi: biên độ tối đa"},
    {"id": "ell_temp_mid", "lesson": "Elliott, Bài 08", "scope": "stocks", "expect": "worse", "text": "Đóng cửa dưới đường giữa kênh tạm (đỉnh 1-3, đáy 2): báo sớm sóng 4"},
    {"id": "ell_temp_edge", "lesson": "Elliott, Bài 08", "scope": "stocks", "expect": "worse", "text": "Đóng cửa dưới biên dưới kênh tạm: sóng 3 đã xong"},
    {"id": "ell_corr_out", "lesson": "Elliott, Bài 08", "scope": "stocks", "expect": "better", "text": "Đóng cửa trên biên trên kênh nhịp chỉnh: điểm vào thứ nhất"},
    {"id": "ell_corr_back", "lesson": "Elliott, Bài 08", "scope": "stocks", "expect": "better", "text": "Vượt kênh nhịp chỉnh, về lại biên kênh rồi bật lên: điểm vào thứ hai"},
    {"id": "ell_fib_week", "lesson": "Elliott, Bài 08", "scope": "stocks", "expect": "worse", "text": "Tuần giảm ngay sau tuần tăng thứ 5, 8, 13, 21…: vào nhịp chỉnh"},
    {"id": "ell_shallow", "lesson": "Elliott, Bài 09", "scope": "stocks", "expect": "worse", "text": "Nhịp chỉnh đủ kết cấu nhưng lùi dưới 1/3 và ngắn hơn nhịp tăng: còn mở rộng"},
    {"id": "ell_tri_least", "lesson": "Elliott, Bài 09", "scope": "stocks", "expect": "better", "text": "Tam giác trong nhịp tăng vừa xong, khối lượng thấp nhất ở sóng E: tăng tiếp"},
    {"id": "ell_rsi_both", "lesson": "Elliott, Bài 10", "scope": "stocks", "expect": "better", "text": "Đóng cửa vượt đỉnh gần nhất, RSI cũng vượt đỉnh RSI cũ: tăng bùng nổ"},
    {"id": "ell_rsi_alone", "lesson": "Elliott, Bài 10", "scope": "stocks", "expect": "worse", "text": "Đóng cửa vượt đỉnh gần nhất mà RSI chưa vượt đỉnh RSI cũ: thiếu xác nhận"},
    {"id": "ell_rsi_fifth", "lesson": "Elliott, Bài 10", "scope": "stocks", "expect": "worse", "text": "Vừa đủ 5 sóng tăng, RSI sóng 5 thấp hơn sóng 3: vắt kiệt động lượng"},
    {"id": "ell_base_lost", "lesson": "Elliott, Bài 11", "scope": "stocks", "expect": "worse", "text": "Đủ 5 sóng tăng rồi đóng cửa dưới đường qua đáy sóng 2 và 4 (kênh cuối): hết 5 sóng"},
    {"id": "ell_corr_mid", "lesson": "Elliott, Bài 11", "scope": "stocks", "expect": "better", "text": "Nhịp chỉnh flat, zigzag đủ A-B-C rồi đóng cửa trên đường giữa kênh: bắt đầu theo dõi"},
    {"id": "ell_corr_b", "lesson": "Elliott, Bài 11", "scope": "stocks", "expect": "better", "text": "Nhịp chỉnh flat, zigzag đủ A-B-C rồi đóng cửa trên đỉnh B: xác nhận hết nhịp chỉnh"},
    {"id": "ell_fall_count", "lesson": "Elliott, Bài 11", "scope": "stocks", "expect": "worse", "text": "Nhịp giảm đếm ra 5, 9, 13… sóng: sóng đẩy giảm, còn giảm tiếp"},
    {"id": "ell_macd_lost", "lesson": "Elliott, Bài 12", "scope": "stocks", "expect": "worse", "text": "MACD ngày cắt xuống Signal khi đang âm: xác suất giảm mạnh rất cao"},
    {"id": "ell_macd_tired", "lesson": "Elliott, Bài 12", "scope": "stocks", "expect": "worse", "text": "Đỉnh, đáy giá còn tăng mà MACD ngày dưới Signal và đi xuống: xu hướng tăng suy yếu"},
    {"id": "ell_sling_up", "lesson": "Elliott, Bài 12", "scope": "stocks", "expect": "better", "text": "Slingshot tăng: đáy giá cao hơn mà Histogram đâm sâu hơn: tăng tiếp"},
    {"id": "ell_sling_down", "lesson": "Elliott, Bài 12", "scope": "stocks", "expect": "worse", "text": "Slingshot giảm: đỉnh giá thấp hơn mà Histogram cao hơn: giảm tiếp"},
    {"id": "ell_hist_low", "lesson": "Elliott, Bài 12", "scope": "stocks", "expect": "better", "text": "Phân kỳ kín: đáy giá thấp hơn hoặc bằng mà Histogram cạn hơn: đảo chiều tăng"},
    {"id": "ell_sto_low", "lesson": "Elliott, Bài 12", "scope": "stocks", "expect": "better", "text": "Giá đi ngang, Stochastic ngày xuống tới 20 (quá bán): sắp hồi"},
    {"id": "ell_sto_high", "lesson": "Elliott, Bài 12", "scope": "stocks", "expect": "worse", "text": "Giá đi ngang, Stochastic ngày lên tới 80 (quá mua): sắp chỉnh"},
    {"id": "ell_cut5", "lesson": "Elliott, Bài 13", "scope": "stocks", "expect": "worse", "text": "Đủ 5 sóng tăng mà đỉnh sóng 5 không vượt đỉnh sóng 3 (sóng 5 cụt): đảo chiều giảm"},
    {"id": "ell_first_five", "lesson": "Elliott, Bài 13", "scope": "stocks", "expect": "worse", "text": "Nhịp giảm đầu từ đỉnh có 5 sóng con: mới là sóng A, còn giảm tiếp"},
    {"id": "ell_same_shape", "lesson": "Elliott, Bài 13", "scope": "stocks", "expect": "better", "text": "Hai nhịp chỉnh liền nhau cùng kiểu (zigzag hoặc flat): sắp vào sóng 3 của sóng 3"},
    {"id": "ell_four_steps", "lesson": "Elliott, Bài 14", "scope": "stocks", "expect": "better", "text": "Nến thân lớn vượt cạnh trên nằm ngang của kênh 20 phiên, đủ Williams %R, MACD, Stochastic: mua"},
    {"id": "ell_wr_middle", "lesson": "Elliott, Bài 14", "scope": "stocks", "expect": "better", "text": "Williams %R 20 phiên lên trên mức 50 lần đầu trong 20 phiên: vào xu hướng tăng"},
    {"id": "ell_sto_phase", "lesson": "Elliott, Bài 14", "scope": "stocks", "expect": "better", "text": "Stochastic ngắn cắt lên, đồng pha với MACD và Stochastic dài: tăng tiếp"},
    {"id": "ell_flat_lost", "lesson": "Elliott, Bài 14", "scope": "stocks", "expect": "worse", "text": "Đóng cửa dưới cạnh dưới nằm ngang của kênh 20 phiên: giảm tiếp"},
    {"id": "ell_gold", "lesson": "Elliott, Bài 15", "scope": "stocks", "expect": "better", "text": "Khung tháng và tuần tăng, MACD ngày cắt lên Signal: điểm mua vàng, an toàn nhất"},
    {"id": "ell_chase", "lesson": "Elliott, Bài 16", "scope": "stocks", "expect": "worse", "text": "Đóng cửa trên MA30 lần đầu khi EMA6, MA10 chưa lên theo: mua đuổi"},
    {"id": "ell_chase_cross", "lesson": "Elliott, Bài 16", "scope": "stocks", "expect": "better", "text": "Chờ EMA6, MA10 cùng lên trên MA30, nến Heiken Ashi xanh: lúc nên mua"},
    {"id": "ell_three_steps", "lesson": "Elliott, Bài 16", "scope": "stocks", "expect": "better", "text": "Phá vỡ đủ ba bước: nến thân lớn vượt kênh 20 phiên, xếp đủ lớp tăng, RSI và Stochastic dưới 80"},
    {"id": "ell_hot_week", "lesson": "Elliott, Bài 16", "scope": "stocks", "expect": "worse", "text": "Vượt kênh 20 phiên khi Stochastic tuần trên 80: chỉ là sóng 5, dễ đảo chiều"},
    {"id": "ell_hot_day", "lesson": "Elliott, Bài 16", "scope": "stocks", "expect": "worse", "text": "Vượt kênh 20 tuần khi Stochastic ngày trên 80: sẽ lùi trước, nên chờ"},
    {"id": "ell_bounce_near", "lesson": "Elliott, Bài 16", "scope": "stocks", "expect": "worse", "text": "Đang xếp lớp giảm, hồi chỉ chạm EMA6, MA10 rồi nến đỏ lại: giảm tiếp"},
    {"id": "ell_bounce_base", "lesson": "Elliott, Bài 16", "scope": "stocks", "expect": "worse", "text": "Đang xếp lớp giảm, hồi chạm MA30 rồi nến đỏ lại: giảm tiếp"},
    {"id": "ell_buy_third", "lesson": "Elliott, Bài 17", "scope": "stocks", "expect": "better", "text": "MACD, Stochastic dài cùng tăng, Stochastic ngắn chỉnh rồi cắt lên lại: lúc mua"},
    {"id": "ell_sell_third", "lesson": "Elliott, Bài 17", "scope": "stocks", "expect": "worse", "text": "MACD, Stochastic dài cùng giảm, Stochastic ngắn hồi rồi cắt xuống lại: lúc bán"},
    {"id": "ell_sto_against", "lesson": "Elliott, Bài 17", "scope": "stocks", "expect": "worse", "text": "Stochastic ngắn cắt lên khi MACD dương đang dốc xuống dưới Signal: sóng cuối"},
    {"id": "ell_break_calm", "lesson": "Elliott, Bài 17", "scope": "stocks", "expect": "better", "text": "Vượt kênh 20 phiên, MACD trên Signal, Stochastic dài 40 đến 60: phá vỡ thật"},
    {"id": "ell_add_hot", "lesson": "Elliott, Bài 17", "scope": "stocks", "expect": "worse", "text": "Tuần trên đường giữa kênh, Stochastic ngắn cắt lên khi Stochastic dài trên 80: bỏ lệnh gia tăng"},
    {"id": "ell_low_third", "lesson": "Elliott, Bài 17", "scope": "stocks", "expect": "better", "text": "Phân kỳ MACD tuần ba lần ở đáy rồi đóng cửa trên Confirm: đảo chiều tăng"},
    {"id": "ell_high_third", "lesson": "Elliott, Bài 17", "scope": "stocks", "expect": "worse", "text": "Phân kỳ MACD tuần ba lần ở đỉnh rồi đóng cửa dưới Confirm: đảo chiều giảm"},
    {"id": "ell_fail_up", "lesson": "Elliott, Bài 18", "scope": "stocks", "expect": "better", "text": "Double Fail Swing ngày: hai nến đỏ đáy thấp dần rồi đóng cửa trên đỉnh nến thứ hai: đảo chiều tăng"},
    {"id": "ell_fail_down", "lesson": "Elliott, Bài 18", "scope": "stocks", "expect": "worse", "text": "Double Fail Swing ngày: hai nến xanh đỉnh cao dần rồi đóng cửa dưới đáy nến thứ hai: đảo chiều giảm"},
    {"id": "ell_fail_week_up", "lesson": "Elliott, Bài 18", "scope": "stocks", "expect": "better", "text": "Double Fail Swing tuần, chiều tăng"},
    {"id": "ell_fail_week_down", "lesson": "Elliott, Bài 18", "scope": "stocks", "expect": "worse", "text": "Double Fail Swing tuần, chiều giảm"},
    {"id": "ell_three_highs", "lesson": "Elliott, Bài 18", "scope": "stocks", "expect": "worse", "text": "Ba đỉnh ngang nhau, giá đóng cửa dưới đáy thấp nhất ở giữa: đảo chiều giảm"},
    {"id": "ell_three_lows", "lesson": "Elliott, Bài 18", "scope": "stocks", "expect": "better", "text": "Ba đáy ngang nhau, giá đóng cửa trên đỉnh cao nhất ở giữa: đảo chiều tăng"},
    {"id": "ell_neck_down", "lesson": "Elliott, Bài 18", "scope": "stocks", "expect": "worse", "text": "Vai đầu vai, thủng đường cổ, thử lại rồi quay xuống: điểm vào thứ hai, giảm tiếp"},
    {"id": "ell_neck_up", "lesson": "Elliott, Bài 18", "scope": "stocks", "expect": "better", "text": "Vai đầu vai ngược, vượt đường cổ, thử lại rồi quay lên: điểm vào thứ hai, tăng tiếp"},
    {"id": "ell_island_top", "lesson": "Elliott, Bài 19", "scope": "stocks", "expect": "worse", "text": "Ốc đảo đỉnh: gap cứng lên, tối đa 20 phiên trơ trọi rồi gap cứng xuống: đảo chiều giảm"},
    {"id": "ell_island_low", "lesson": "Elliott, Bài 19", "scope": "stocks", "expect": "better", "text": "Ốc đảo đáy: gap cứng xuống, tối đa 20 phiên trơ trọi rồi gap cứng lên: đảo chiều tăng"},
    {"id": "ell_gap_out", "lesson": "Elliott, Bài 19", "scope": "stocks", "expect": "better", "text": "Gap cứng lên, đóng cửa vượt vùng đi ngang hẹp 20 phiên: gap bứt phá, bắt đầu sóng mới"},
    {"id": "ell_gap_tired", "lesson": "Elliott, Bài 19", "scope": "stocks", "expect": "worse", "text": "Gap mềm lên khi đã tăng từ 30% trong 60 phiên: gap cạn kiệt, sóng 5 sắp xong"},
    {"id": "ell_gap_fall", "lesson": "Elliott, Bài 19", "scope": "stocks", "expect": "worse", "text": "Gap cứng xuống: lực bán áp đảo, giảm tiếp"},
    {"id": "ell_gap_lost", "lesson": "Elliott, Bài 19", "scope": "stocks", "expect": "worse", "text": "Đóng cửa xuyên xuống dưới gap cứng lên trong 60 phiên: gap bị phá vỡ"},
    {"id": "ell_even", "lesson": "Elliott, Bài 21", "scope": "stocks", "expect": "better", "text": "Vượt đỉnh sóng 1 khi sóng 1 đã lấy lại hết nhịp giảm trước (cân bằng sóng): đảo chiều thật"},
    {"id": "ell_uneven", "lesson": "Elliott, Bài 21", "scope": "stocks", "expect": "worse", "text": "Vượt đỉnh sóng 1 khi sóng 1 chưa lấy lại hết nhịp giảm trước: chỉ là nhịp hồi"},
    {"id": "ell_agree_up", "lesson": "Elliott, Bài 22", "scope": "stocks", "expect": "better", "text": "Nến Heiken Ashi, EMA6, MA10, MA30 xếp lớp tăng và RSI > MA9 > EMA45, khung ngày: tăng mạnh"},
    {"id": "ell_agree_down", "lesson": "Elliott, Bài 22", "scope": "stocks", "expect": "worse", "text": "Nến Heiken Ashi, EMA6, MA10, MA30 xếp lớp giảm và RSI < MA9 < EMA45, khung ngày: giảm mạnh"},
    {"id": "ell_agree_week_up", "lesson": "Elliott, Bài 22", "scope": "stocks", "expect": "better", "text": "Nến Heiken Ashi, EMA6, MA10, MA30 xếp lớp tăng và RSI > MA9 > EMA45, khung tuần: tăng mạnh"},
    {"id": "ell_agree_week_down", "lesson": "Elliott, Bài 22", "scope": "stocks", "expect": "worse", "text": "Nến Heiken Ashi, EMA6, MA10, MA30 xếp lớp giảm và RSI < MA9 < EMA45, khung tuần: giảm mạnh"},
    {"id": "ell_rsi_base", "lesson": "Elliott, Bài 22", "scope": "stocks", "expect": "better", "text": "RSI ngày lùi về đường nền EMA45 rồi cắt lên lại MA9: điểm gia tăng an toàn"},
    {"id": "ell_rsi_under", "lesson": "Elliott, Bài 22", "scope": "stocks", "expect": "worse", "text": "RSI ngày vượt EMA45 khi giá còn dưới MA30 và khung tuần đang giảm: chỉ là nhịp hồi"},
    {"id": "ell_shoulder_down", "lesson": "Elliott, Bài 23", "scope": "stocks", "expect": "worse", "text": "Vai đầu vai, sau khi thủng đường cổ đóng cửa dưới cả đáy cạnh vai phải: điểm vào thứ hai, giảm tiếp"},
    {"id": "ell_shoulder_up", "lesson": "Elliott, Bài 23", "scope": "stocks", "expect": "better", "text": "Vai đầu vai ngược, sau khi vượt đường cổ đóng cửa trên cả đỉnh cạnh vai phải: điểm vào thứ hai, tăng tiếp"},
    {"id": "ell_edge_hot", "lesson": "Elliott, Donchian", "scope": "stocks", "expect": "worse", "text": "Nến thân lớn vượt cạnh trên nằm ngang của kênh 20 phiên lúc RSI từ 70 (quá mua): bẫy, không mua"},
    {"id": "ell_engulf_top", "lesson": "Elliott, Donchian", "scope": "stocks", "expect": "worse", "text": "Đang tăng, nến nhấn chìm giảm ở cạnh trên nằm ngang của kênh 20 phiên: giảm mạnh"},
    {"id": "ell_engulf_low", "lesson": "Elliott, Donchian", "scope": "stocks", "expect": "better", "text": "Đang tăng, nến nhấn chìm giảm gần đường giữa hoặc cạnh dưới của kênh 20 phiên: tín hiệu giảm yếu, giá bật lại"},
    {"id": "ell_week_edge", "lesson": "Elliott, Donchian", "scope": "stocks", "expect": "worse", "text": "Nến tuần thân lớn vượt cạnh trên nằm ngang của kênh 20 tuần lúc RSI tuần từ 65: bẫy, không mua"},
)


def _r(v: float | None) -> float | None:
    return None if v is None else round(float(v), 4) + 0.0


def _verdict(differs: bool | None, gap: float, expect: str) -> str:
    if differs is None:
        return "few"
    if not differs:
        return "none"
    return "yes" if (gap > 0) == (expect == "better") else "opposite"


def overall(verdicts) -> str:
    seen = set(verdicts)
    if {"yes", "opposite"} <= seen:
        return "mixed"
    return next((v for v in ("yes", "opposite", "none") if v in seen), "few")


def _totals(pairs: list[tuple[int, float]]) -> dict[int, tuple[float, int]]:
    out: dict[int, tuple[float, int]] = {}
    for i, v in pairs:
        total, n = out.get(i, (0.0, 0))
        out[i] = total + v, n + 1
    return out


def _one_cut(mine: dict, theirs: dict, h: int, start: int) -> tuple[float | None, int, bool | None]:
    """(average gap, windows, whether it is clear or None with too few): windows of h sessions, the first one ending `start` sessions early."""
    sums = []
    for side in (mine, theirs):
        by = defaultdict(lambda: [0.0, 0])
        for i, (total, n) in side.items():
            w = by[(i + start) // h]
            w[0] += total
            w[1] += n
        sums.append(by)
    gaps = [total / n - sums[1][w][0] / sums[1][w][1] for w, (total, n) in sums[0].items() if w in sums[1]]
    gap = statistics.fmean(gaps) if gaps else None
    if len(gaps) < ENOUGH:
        return gap, len(gaps), None
    spread = statistics.stdev(gaps)
    return gap, len(gaps), abs(gap) > 1e-12 and (spread < 1e-12 or abs(gap) / (spread / len(gaps) ** 0.5) >= float(t_needed(len(gaps) - 1)))


def _most(cuts: list[tuple[float | None, int, bool | None]]) -> tuple[float | None, int, bool | None]:
    """(average gap, starts that find it clear and on that side, whether they are over half; None when over half could not be judged)."""
    gaps = [g for g, _, _ in cuts if g is not None]
    gap = statistics.fmean(gaps) if gaps else None
    clear = sum(bool(differs) and (g > 0) == (gap > 0) for g, _, differs in cuts)
    judged = sum(differs is not None for _, _, differs in cuts)
    return gap, clear, None if judged * 2 <= len(cuts) else clear * 2 > len(cuts)


def block_test(events: list[tuple[int, float]], usual: list[tuple[int, float]], *, h: int, expect: str) -> dict:
    """events, usual: (VN-Index session number, what followed). windows: at the start in the middle; gap: the average over the starts; clear: how many
    of the `cuts` starts find it clear."""
    mine, theirs = _totals(events), _totals(usual)
    cuts = [_one_cut(mine, theirs, h, h * k // CUTS) for k in range(CUTS)]
    gap, clear, differs = _most(cuts)
    values, base = [v for _, v in events], [v for _, v in usual]
    return {"n": len(values), "windows": statistics.median_low(w for _, w, _ in cuts), "cuts": CUTS, "clear": clear, "median": _r(statistics.median(values)) if values else None, "usual": _r(statistics.median(base)) if base else None,
            "won": _r(sum(v > 0 for v in values) / len(values)) if values else None, "usual_won": _r(sum(v > 0 for v in base) / len(base)) if base else None,
            "gap": _r(gap), "verdict": _verdict(differs, gap or 0.0, expect)}


def _halves(events: list[tuple[int, float]], usual: list[tuple[int, float]], cut: int, *, h: int, expect: str) -> dict[str, dict]:
    """The same test on what came before VN-Index session `cut`, and on what came from it on; a moment belongs to the day it was met."""
    side = {"before": lambda i: i < cut, "since": lambda i: i >= cut}
    return {k: block_test([e for e in events if of(e[0])], [e for e in usual if of(e[0])], h=h, expect=expect) for k, of in side.items()}


def macd_case(line: float | None, signal: float | None) -> str | None:
    """The lesson's four cases: the MACD line's side of zero, and whether it is over its signal."""
    return None if line is None or signal is None else f"{'pos' if line > 0 else 'neg'}_{'up' if line > signal else 'down'}"


def ambushes(cases: list[str | None]) -> list[int]:
    """Where MACD crosses back over its signal above zero, having dipped under it there since it last came above zero."""
    return [i for i in range(1, len(cases)) if cases[i] == "pos_up" and cases[i - 1] == "pos_down"]


def _moments(b: dict, at: int | None = None) -> dict[str, list[int]]:
    """Rule -> the sessions it speaks of, "usual" included, for one ticker. A lasting state is read each GRID sessions, or only at `at`."""
    c, high, low, vol, value = b["close"], b["high"], b["low"], b["volume"], b["value"]
    n, out = len(c), defaultdict(list)
    traded = lambda i: sum(value[i - 20:i]) / 20 >= MIN_VALUE  # noqa: E731
    trend = swings(c)
    lines = {k: sma(c, k) for k in (20, 50, 200)}
    cases, strength = [macd_case(a, s) for a, s in zip(*macd(c))], rsi(c)
    grid = range(WARM, n, GRID) if at is None else range(at, at + 1)
    for i in grid:
        if not traded(i):
            continue
        out["usual"].append(i)
        if cases[i]:
            out[f"macd_{cases[i]}"].append(i)
        whole = None if strength[i] is None else int(strength[i] + 0.5)
        if whole is not None and not RSI_LOW < whole < RSI_HIGH:
            out["rsi_high" if whole >= RSI_HIGH else "rsi_low"].append(i)
            if not RSI_UNDER < whole < RSI_OVER:
                out["rsi_over80" if whole >= RSI_OVER else "rsi_under20"].append(i)
        if trend["state"][i] in ("up", "down"):
            out[f"dow_{trend['state'][i]}"].append(i)
        for k, line in lines.items():
            if line[i] is not None and c[i] != line[i]:
                out[f"ma{k}_{'above' if c[i] > line[i] else 'below'}"].append(i)
        price, volume = c[i] / c[i - 20] - 1, sum(vol[i - 19:i + 1]) / max(1.0, sum(vol[i - 39:i - 19])) - 1
        if abs(price) >= MOVE and abs(volume) >= SHIFT:
            out[("up" if price > 0 else "down") + ("_more" if volume > 0 else "_less")].append(i)
    for k, p in enumerate(trend["pivots"]):  # the first return to each high or low while it is the newest of its kind
        later = next((q["known"] for q in trend["pivots"][k + 1:] if q["kind"] == p["kind"]), n)
        for i in range(max(WARM, p["known"] + SETTLED), min(later, n, p["at"] + REACH)):
            away = c[i] / p["price"] - 1
            if (0 <= away <= NEAR) if p["kind"] == "low" else (-NEAR <= away < 0):
                if traded(i):
                    out["old_low" if p["kind"] == "low" else "old_high"].append(i)
                break
    for i in ambushes(cases):
        if i >= WARM and traded(i):
            out["macd_ambush"].append(i)
    for i in range(WARM, n):
        if c[i - 1] >= lines[20][i - 1] and c[i] < lines[20][i] and cases[i] and traded(i):
            out[f"ma20_lost_{cases[i][:3]}"].append(i)
    found = defaultdict(set)  # one session passing two old highs is one moment
    passed = first_breaks(c, high, low, trend["pivots"])
    for p in passed:
        if p["closed"] is not None:
            found["high_closed" if p["kind"] == "high" else "low_closed"].add(p["closed"])
        if p["kind"] == "high" and p["touched"] is not None:
            found["high_wick"].add(p["touched"])
        if p["kind"] == "high" and p["closed"] is not None:
            top = 0.0
            for i in range(p["closed"], min(n, p["closed"] + RETEST + 1)):
                top = max(top, c[i])
                if top >= p["price"] * (1 + LEFT) and c[i] <= p["price"] * (1 + BACK):
                    found["high_retest"].add(i)
                    break
    for rule, sessions in found.items():
        out[rule] += [i for i in sorted(sessions) if i >= WARM and traded(i)]
    for group in (room_moments(c, high, low, trend["pivots"], warm=WARM if at is None else at, grid=GRID if at is None else 1), channel_moments(b["days"], c, high, low), turn_moments(trend["pivots"]),
                  hinge_moments(b["days"], high, low, c), {"ma_order": stacked(c, grid), "start_lost": start_lost(c, trend["pivots"])}, step_moments(b["days"], low, c, trend["pivots"], grid)):
        for rule, sessions in group.items():
            out[rule] += [i for i in sessions if i >= WARM and traded(i)]
    level = medium_term(b["days"], c, grid) | {"retest_passed": retest_passed(c, vol, trend["pivots"]), "strong_day": strong_days(c, vol),
                                                               "distribution": distribution(high, low, c, vol), "high_loud": loud(vol, out["high_closed"])}
    for rule, sessions in level.items():
        out[rule] += [i for i in sessions if i >= WARM and traded(i)]
    for i, way in crosses(c):
        if traded(i):
            out["golden" if way == "up" else "death"].append(i)
    done = weeks([(date.fromisoformat(d), v) for d, v in zip(b["days"], c)])
    closes = [v for _, _, v in done]
    week_cases, seen, k = [macd_case(a, s) for a, s in zip(*macd(closes))], [], 0
    for i in range(n):
        k += k < len(done) and done[k][0] == i
        seen.append(week_cases[k - 1] if k else None)
    way = lambda i: None if lines[200][i] is None or lines[50][i] == lines[200][i] else "up" if lines[50][i] > lines[200][i] else "down"  # noqa: E731
    ends = [i for i, _, _ in done]
    spans = [slice(a + 1, z + 1) for a, z in zip([-1, *ends], ends)]
    months = [i for i in range(n - 1) if b["days"][i][:7] != b["days"][i + 1][:7]]
    opens = b.get("open")

    def bars(last: list[int]) -> dict:
        parts = [slice(a + 1, z + 1) for a, z in zip([-1, *last], last)]
        return {"open": opens and [opens[p.start] for p in parts], "high": [max(high[p]) for p in parts], "low": [min(low[p]) for p in parts], "close": [c[i] for i in last]}
    weekly = rsi(closes)
    candles, week = {"open": opens, "high": high, "low": low, "close": c}, bars(ends)
    for group in (reversal_moments(candles, trend["pivots"], strength, found["low_closed"], ends, week, weekly, grid), pattern_moments(c, trend["pivots"], strength), filter_moments(strength, ends, closes, weekly, passed, way, grid), intensity_moments(candles, ends, week, months, bars(months)), rsi_moments(c, strength, ends, weekly, trend["pivots"], way), macd_moments(c, ends, closes, trend["pivots"]), elliott_moments(c, vol, trend["pivots"]), diagonal_moments(c, trend["pivots"]), correction_moments(c), complex_moments(c, vol), dip_moments(c, trend["pivots"], grid), extension_moments(c, vol, trend["pivots"], grid), mark_moments(c, low, trend["pivots"], ends, closes), balance_moments(c, vol), momentum_moments(c, strength, trend["pivots"]), final_moments(c, trend["pivots"]), oscillator_moments(c, high, low), shape_moments(c, trend["pivots"]), break_moments(opens, high, low, c), {"ell_gold": golden(c, ends, months)}, strength_moments(candles, ends, week, strength), phase_moments(candles, ends, week, trend["pivots"]), pattern_rules(c, trend["pivots"], candles, ends, week), gap_rules(opens, high, low, c), engulf_moments(opens, high, low, c), week_edge(week, ends, weekly), agreement_moments(candles, ends, week, strength, weekly),
                  donchian_moments(ends, [max(high[w]) for w in spans], [min(low[w]) for w in spans], closes, [sum(vol[w]) for w in spans], strength, way)):
        for rule, sessions in group.items():
            out[rule] += [i for i in sessions if i >= WARM and traded(i)]
    for rule, sessions in breakout_moments(c, trend["pivots"], cases, seen).items():
        out[rule] += [i for i in sessions if i >= WARM and traded(i)]
        if rule == "break_line":
            out["break_line_neg"] = [i for i in out[rule] if (cases[i] or "").startswith("neg")]
    out["macd_ambush_week"] = [done[k][0] for k in ambushes(week_cases) if done[k][0] >= WARM and traded(done[k][0])]
    slow, was = sma(closes, 10), False
    for k, state in enumerate(week_states(closes)):
        i = done[k][0]
        far = slow[k] is not None and closes[k] / slow[k] - 1 >= FAR
        if i >= WARM and traded(i):
            if state in ("up", "down") and (k % WEEKS == 0 if at is None else k == len(done) - 1):
                out[f"week_{state}"].append(i)
            if far and not was:
                out["week_far"].append(i)
        was = far
    last = -GRID
    for i in range(max(WARM, BURST_BASE), n):
        usual = sum(vol[i - BURST_BASE:i]) / BURST_BASE
        if i - last < GRID or not float(BURST_RISE) <= c[i] / c[i - 1] - 1 <= float(BURST_MOST) or vol[i] < float(BURST_VOLUME) * usual or not traded(i):
            continue
        last = i
        out["burst_chase"].append(i)
        half = (min(low[i], c[i - 1]) + c[i]) / 2
        back = next((j for j in range(i + 1, min(n, i + BURST_BACK + 1)) if c[j] <= half), None)
        if back is not None:
            out["burst_half"].append(back)
            if vol[back] < vol[i] / 2:
                out["burst_half_quiet"].append(back)
    return out


STATES = frozenset({"dow_up", "dow_down", "up_more", "up_less", "down_more", "down_less", "room_narrow", "low_near", "high_near", "ma_order", "month_filter", "week_up", "week_down",
                    "signs_three", "flat60", "clear_rise", "steps_buy", "steps_dip", "steps_sell", "steps_bounce", "rsi_high", "rsi_low", "rsi_over80", "rsi_under20", "rsi_d_mid", "rsi_w_mid", "week_sto20", "ell_dip_long", "ell_few_down", "ell_few_up", *(f"macd_{a}_{z}" for a in ("pos", "neg") for z in ("up", "down")),
                    *(f"ma{n}_{side}" for n in (20, 50, 200) for side in ("above", "below"))})
COMPARED = frozenset({"pace_fast", "pace_slow", "large_high", "middle_high", "middle_low"})  # told only beside the other tickers of VN100


def matches_now(b: dict, *, week_over: bool) -> dict[str, int]:
    """Rule -> sessions since its newest moment, for one ticker, by the very code the rules are measured with; a lasting state only when it holds
    at the last session (0). week_over: the last session's week is finished. Its weekly bars are then closed by one more row in the next week,
    which is itself never told. COMPARED rules are not here."""
    n = len(b["close"])
    if n <= WARM:
        return {}
    if week_over:
        last = date.fromisoformat(b["days"][-1])
        c = b["close"][-1]
        more = {"days": (last + timedelta(days=7 - last.weekday())).isoformat(), "open": c, "close": c, "high": c, "low": c, "volume": 0.0, "value": 0.0}
        b = {k: [*v, more[k]] for k, v in b.items()}
    out = {}
    for rule, sessions in _moments(b, at=n - 1).items():
        known = [i for i in sessions if i < n]
        if rule != "usual" and known and (rule not in STATES or known[-1] == n - 1 or rule in ("week_up", "week_down")):
            out[rule] = 0 if rule in STATES else n - 1 - max(known)
    return out


def _index_moments(index: list[tuple[str, float]], whole: dict[str, dict[str, float]], banks: set[str]) -> tuple[dict[str, list[int]], dict[str, set[int]]]:
    """(rule -> its sessions, rule -> every session at which it could be told)."""
    days, level = [d for d, _ in index], [v for _, v in index]
    out: dict[str, list[int]] = defaultdict(list)
    told: dict[str, set[int]] = defaultdict(set)
    for i, s in enumerate(swings(level)["state"]):
        if s:
            told["index_dow_up"].add(i)
            told["index_dow_down"].add(i)
        if s in ("up", "down"):
            out[f"index_dow_{s}"].append(i)
    for i in range(20, len(level)):
        moves = {s: q[days[i]] / q[days[i - 20]] - 1 for s, q in whole.items() if days[i] in q and days[i - 20] in q}
        held = [m for s, m in moves.items() if s in banks]
        rose = level[i] / level[i - 20] - 1 >= RISE
        if len(moves) >= MANY:
            told["index_weak_rise"].add(i)
            if rose and sum(m < 0 for m in moves.values()) * 2 > len(moves):
                out["index_weak_rise"].append(i)
        if len(held) >= SOME_BANKS:
            told["index_no_banks"].add(i)
            if rose and statistics.median(held) <= 0:
                out["index_no_banks"].append(i)
    _lopsided(days, level, whole, out, told)
    return out, told


def _lopsided(days: list[str], level: list[float], whole: dict[str, dict[str, float]], out: dict[str, list[int]], told: dict[str, set[int]]) -> None:
    """Bài 08: LOPSIDED times as many tickers rose as fell while VN-Index was low, or fell as rose while it lay flat near its high. Each is set
    against the other sessions of the same kind, so what is measured is the lopsided day, not the place it came in."""
    place, up, down = {d: i for i, d in enumerate(days)}, [0] * len(days), [0] * len(days)
    for prices in whole.values():
        before = None
        for d in sorted(d for d in prices if d in place):
            i, c = place[d], prices[d]
            if before and before[0] == i - 1:
                up[i] += c > before[1]
                down[i] += c < before[1]
            before = (i, c)
    for i in range(YEAR, len(level)):
        if up[i] + down[i] < MANY:
            continue
        away = level[i - 1] / max(level[i - YEAR:i]) - 1
        if away <= DEEP:
            told["index_up_low"].add(i)
            if up[i] >= LOPSIDED * down[i]:
                out["index_up_low"].append(i)
        if away >= -FLAT_NEAR and abs(level[i - 1] / level[i - 21] - 1) <= FLAT:
            told["index_down_flat"].add(i)
            if down[i] >= LOPSIDED * up[i]:
                out["index_down_flat"].append(i)


def _listed(b: dict, index: list[tuple[str, float]]) -> dict:
    """Only the sessions VN-Index has too."""
    known = {d for d, _ in index}
    keep = [i for i, d in enumerate(b["days"]) if d in known]
    return {k: [v[i] for i in keep] for k, v in b.items()}


def _index_test(days: list[date], rest: list[date], returns: dict, position: dict[date, int], *, h: int, expect: str) -> dict:
    """What VN-Index did after `days`, beside the other days on which the rule could be told."""
    g, u = group_summary(days, returns, position, h=h, rest=rest), group_summary(rest, returns, position, h=h)
    gap = float(g["mean"]) - float(u["mean"]) if g["mean"] and u["mean"] else 0.0
    few = g["n_independent"] < ENOUGH
    num = lambda v: None if v is None else float(v)  # noqa: E731
    return {"n": g["n"], "windows": g["n_independent"], "median": num(g["median"]), "usual": num(u["median"]), "won": num(g["win_rate"]), "usual_won": num(u["win_rate"]),
            "rose": num(g["win_rate"]), "usual_rose": num(u["win_rate"]),
            "gap": _r(gap) if g["mean"] else None, "verdict": _verdict(None if few else g["differs"], gap, expect)}


def check_rules(stocks: dict[str, dict], index: list[tuple[str, float]], *, whole: dict[str, dict[str, float]], banks: set[str], split: str = SPLIT) -> list[dict]:
    """stocks: ticker -> {"days", "close", "high", "low", "volume", "value"} and "open" when every session has one (adjusted prices); index: (day, close) of VN-Index; whole: every HOSE
    ticker's closes by day; split: the first day of the later of the two periods each rule is also measured in, beside the whole."""
    stocks = {s: _listed(b, index) for s, b in stocks.items()}
    number, level = {d: i for i, (d, _) in enumerate(index)}, dict(index)
    after: dict[int, dict[str, list]] = {h: defaultdict(list) for h in HORIZONS}
    own: dict[int, dict[str, list]] = {h: defaultdict(list) for h in HORIZONS}  # the ticker's own change, for the lesson's win rates
    pace = pace_moments(stocks, number, warm=WARM, grid=GRID)
    found = {s: _moments(b) for s, b in stocks.items()}
    size = size_thirds(stocks, {s: {*m.get("high_closed", ()), *m.get("old_low", ())} for s, m in found.items()})
    for s, b in stocks.items():
        third = size.get(s, {})
        sized = {rule: [i for i in found[s].get(of, ()) if third.get(i) == name] for rule, of, name in
                 (("large_high", "high_closed", "large"), ("middle_high", "high_closed", "middle"), ("middle_low", "old_low", "middle"))}
        fast = {rule: [i for i in sessions if sum(b["value"][i - 20:i]) / 20 >= MIN_VALUE] for rule, sessions in pace.get(s, {}).items()}
        for rule, sessions in (found[s] | fast | sized).items():
            for i in sessions:
                for h in HORIZONS:
                    if i + h < len(b["close"]):
                        a, z = b["days"][i], b["days"][i + h]
                        own[h][rule].append(b["close"][i + h] / b["close"][i] - 1)
                        after[h][rule].append((number[a], b["close"][i + h] / b["close"][i] - level[z] / level[a]))
    closes = [(date.fromisoformat(d), Decimal(str(v))) for d, v in index]
    position = {d: i for i, (d, _) in enumerate(closes)}
    moments, told = _index_moments(index, whole, banks)
    returns = {h: forward_returns(closes, h) for h in HORIZONS}
    cut = next((i for i, (d, _) in enumerate(index) if d >= split), len(index))
    out = []
    for rule in RULES:
        found, periods = {}, {"before": {}, "since": {}}
        for h in HORIZONS:
            if rule["scope"] == "stocks":
                rose = lambda k: _r(sum(v > 0 for v in own[h][k]) / len(own[h][k])) if own[h][k] else None  # noqa: E731,B023
                found[str(h)] = block_test(after[h][rule["id"]], after[h]["usual"], h=h, expect=rule["expect"]) | {"rose": rose(rule["id"]), "usual_rose": rose("usual")}
                for k, half in _halves(after[h][rule["id"]], after[h]["usual"], cut, h=h, expect=rule["expect"]).items():
                    periods[k][str(h)] = {f: half[f] for f in SLIM}
                continue
            mine = set(moments[rule["id"]])
            days, rest = [closes[i][0] for i in sorted(mine)], [d for d, _ in closes if position[d] in told[rule["id"]] and position[d] not in mine]
            found[str(h)] = _index_test(days, rest, returns[h], position, h=h, expect=rule["expect"])
            for k, of in (("before", lambda d: position[d] < cut), ("since", lambda d: position[d] >= cut)):
                half = _index_test([d for d in days if of(d)], [d for d in rest if of(d)], returns[h], position, h=h, expect=rule["expect"])
                periods[k][str(h)] = {f: half[f] for f in SLIM}
        out.append({**rule, "h": found, "periods": periods, "verdict": overall([f["verdict"] for f in found.values()])})
    return out


def _holding(closes: list[tuple[date, Decimal]]) -> list[tuple[str, list[bool]]]:
    """(way, whether it is in the index after each session's close). Without an average yet, a way that needs one is out."""
    level = [float(v) for _, v in closes]
    dow = swings(level)["state"]
    ma = {k: sma(level, k) for k in (20, 50, 200)}
    over = lambda a, b: [y is not None and x > y for x, y in zip(a, b)]  # noqa: E731
    done = weeks([(d, v) for (d, _), v in zip(closes, level)])
    week = [v for _, _, v in done]
    above, states = over(week, sma(week, 10)), week_states(week)
    by_ma, by_order, order, k = [], [], False, 0
    for i in range(len(level)):
        if k < len(done) and done[k][0] == i:
            order = states[k] == "up" or (order and states[k] != "down")
            k += 1
        by_ma.append(k > 0 and above[k - 1])
        by_order.append(order)
    daily, weekly = ([macd_case(a, s) for a, s in zip(*macd(v))] for v in (level, week))
    by_macd, k = [], 0
    for i in range(len(level)):
        k += k < len(done) and done[k][0] == i
        by_macd.append(k > 0 and (weekly[k - 1] or "").startswith("pos"))
    return [("hold", [True] * len(level)), ("not_down", [s != "down" for s in dow]), ("only_up", [s == "up" for s in dow]), *((f"ma{n}", over(level, ma[n])) for n in ma),
            ("ma50_200", [x is not None and y is not None and x > y for x, y in zip(ma[50], ma[200])]), ("week10", by_ma), ("week_order", by_order),
            ("macd_up", [(s or "").endswith("up") for s in daily]), ("macd_pos_up", [s == "pos_up" for s in daily]), ("macd_week_pos", by_macd)]


def strategies(closes: list[tuple[date, Decimal]], since: date | None = None) -> list[dict]:
    """Holding VN-Index throughout or by its trend and averages: decided on a close, in force from the next session. since: the first day
    counted; the closes before it only feed the averages."""
    level = [float(v) for _, v in closes]
    start = next((i for i, (d, _) in enumerate(closes) if since and d >= since), 0) or 1
    out = []
    for name, held in _holding(closes):
        grew = peak = 1.0
        worst, changes, inside, was = 0.0, 0, 0, None
        for i in range(start, len(level)):
            on = held[i - 1]
            if was is not None and on != was:
                changes += 1
                grew *= 1 - COST
            was = on
            inside += on
            grew *= level[i] / level[i - 1] if on else 1.0
            peak = max(peak, grew)
            worst = min(worst, grew / peak - 1)
        out.append({"id": name, "grew": round(grew, 2), "worst": _r(worst), "changes": changes, "inside": _r(inside / max(1, len(level) - start))})
    return out
