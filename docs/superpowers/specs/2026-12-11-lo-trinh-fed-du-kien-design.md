# Lộ trình Fed dự kiến (dot plot)

Ngày: 11/12/2026. Kaizen từ bài "Fed tăng lãi suất, dot plot 2027, GDP Việt Nam theo World Bank" (Đi theo dòng tiền, 11/12/2026).

## Mục đích

Trang Vĩ mô đã có lãi suất qua đêm thực tế của Fed (EFFR), lịch họp FOMC và chu kỳ lãi suất, nhưng chưa có điều Fed **dự kiến**: trung vị dự báo lãi suất cuối mỗi năm của các thành viên FOMC (dot plot) và dự báo GDP, lạm phát PCE, thất nghiệp đi kèm. Bảng mới cho thấy kỳ dự báo mới nhất, so với kỳ trước, và biên độ lãi suất mục tiêu hiện hành.

## Nguồn

- FRED (fred.stlouisfed.org, robots.txt cho phép `graph/fredgraph.csv`, Crawl-delay 1): Summary of Economic Projections.
  - Lãi suất: `FEDTARMD` (trung vị), `FEDTARRL`/`FEDTARRH` (thấp nhất/cao nhất trong các thành viên), `FEDTARMDLR` (trung vị dài hạn; ngày của chuỗi này là ngày của từng kỳ dự báo).
  - GDP thực `GDPC1MD`, lạm phát PCE `PCECTPIMD`, PCE lõi `JCXFEMD`, thất nghiệp `UNRATEMD` (trung vị, theo năm).
  - Biên độ mục tiêu: `DFEDTARL`, `DFEDTARU` (theo ngày).
- ALFRED (alfred.stlouisfed.org, robots.txt cho phép `graph/alfredgraph.csv`, Crawl-delay 2): bản lưu của cùng chuỗi theo ngày; kỳ dự báo trước được đọc bằng `vintage_date` = ngày trước kỳ kế tiếp một ngày.

## Hành vi

- Lượt `us-calendar` (mỗi ngày) đọc thêm dự báo vào `data/macro/fed-path.json`. Giữ 4 kỳ gần nhất (khoảng một năm). Kỳ mới nhất đọc lại mỗi ngày từ FRED; kỳ cũ đọc từ ALFRED một lần rồi giữ.
- Kỳ mới nhất chỉ được nhận khi năm đầu tiên của các chuỗi năm trùng năm của kỳ dự báo (FRED chưa cập nhật xong thì giữ bản cũ và ghi lỗi `vintage_mismatch`). Một chuỗi lỗi thì giữ bản đã lưu và ghi lỗi; không lấp số.
- Bảng "Lộ trình Fed dự kiến" trên trang Vĩ mô, đặt sau Mốc chu kỳ lãi suất:
  - Dòng đầu: biên độ mục tiêu hiện hành và ngày có hiệu lực; EFFR mới nhất kèm ngày.
  - Mỗi năm: trung vị lãi suất cuối năm, kỳ trước, thấp–cao, GDP, PCE, PCE lõi, thất nghiệp. Dài hạn ở dòng cuối.
  - "Tương đương" số lần đổi 0,25 điểm so với điểm giữa biên độ hiện hành: (trung vị − điểm giữa) / 0,25, làm tròn đến số nguyên. Ghi rõ cách tính; đây là quy đổi, không phải dự báo của ứng dụng.
  - Chưa có tệp thì ghi "Chưa đọc được dự báo (lượt chạy hằng ngày sẽ đọc)".
- Khi một kỳ dự báo mới xuất hiện (khác kỳ đã báo), gửi một tin Telegram: trung vị lãi suất từng năm và thay đổi so với kỳ trước. Lần đọc đầu tiên không gửi.

## Ngoài phạm vi

- Xác suất CME FedWatch (không có nguồn công khai đọc được theo robots.txt).
- Dự báo của ứng dụng về lãi suất.
