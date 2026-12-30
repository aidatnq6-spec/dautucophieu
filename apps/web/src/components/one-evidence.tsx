// Measured 30/12/2026 on today's VN100 since 2016 with first_outs() of domain/donchian.py (spec 2026-12-28-song-elliott-design.md, Bài 14); fixed records.
export const ONE_EVIDENCE = "Khi giá vừa đóng cửa trên cạnh trên của kênh 20 phiên, các chỉ báo xác nhận gần như luôn cùng thuận, vì đều tính từ chính giá đó. Đo 2.641 lần trên VN100 từ 2016: Williams %R 20 phiên luôn trên mức giữa, %R 5 phiên ở 99,9% số lần, "
  + "MACD trên Signal ở 98%, Stochastic dài đi lên ở 94%; ngày bất kỳ thì mỗi điều chỉ đúng khoảng một nửa. Vì vậy bốn chỉ báo cùng thuận lúc đó nên tính là một bằng chứng, không phải bốn. "
  + "Đủ cả bốn bước mua của Elliott, Bài 14: 163 lần, kém ngày thường 1,2 điểm % sau 20 phiên và 1,7 sau 60 phiên so với VN-Index, không rõ. Bằng chứng khác hẳn phải đến từ chỗ khác giá, như kết quả kinh doanh hay định giá.";

/** Bài 14: the lesson's confirmations at a breakout repeat the breakout. Folded, before a buy. */
export const OneEvidence = () => <details><summary>Nhiều xác nhận, một bằng chứng</summary><p className="caption">{ONE_EVIDENCE}</p></details>;
