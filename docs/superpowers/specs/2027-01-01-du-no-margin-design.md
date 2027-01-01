# Dư nợ cho vay của công ty chứng khoán (01/01/2027, chủ sở hữu duyệt 01/01/2027)

Bước 2/3 của kaizen từ bài "Chứng khoán về đáy 1 năm" (25/12/2026). Bài nói margin đang ở đỉnh lịch sử; khối này cho thấy điều đó đúng về số tiền và chưa đúng khi so với vốn của các công ty chứng khoán.

## Nguồn (đã kiểm 01/01/2027)
- VNDirect `financial_statements`, mẫu 89 (TT334), theo quý: dòng 700001 "Các khoản cho vay" và 14000 "Vốn chủ sở hữu", cho mọi công ty chứng khoán có trong nguồn (45 công ty ở quý 3/2026: 33 mã HOSE, 11 UPCoM, 1 không thấy trong danh sách niêm yết).
- Dòng cho vay gồm cả ứng trước tiền bán; nguồn không tách riêng ký quỹ. Giao diện ghi rõ.
- Bốn quý gần nhất, số được đưa lên khoảng ngày 20 tháng đầu quý sau; công ty cuối cùng muộn nhất ngày 20/08 (quý 2/2026).
- Trước 2021 số công ty trong nguồn thay đổi nhiều (quý 3/2019 mất 29 công ty rồi có lại), nên bảng bắt đầu từ quý 1/2021; từ đó mỗi quý có 43 đến 45 công ty.

| Cuối quý | Cho vay (nghìn tỷ) | ÷ vốn chủ |
|---|---|---|
| 4/2021 | 139,0 | 1,30 |
| 4/2022 | 83,3 | 0,55 |
| 4/2025 | 317,5 | 0,99 |
| 3/2026 | 353,9 | 0,95 |

## Hành vi (trang Thị trường, sau "VN-Index khi bỏ nhóm Vingroup")
Khối **Dư nợ cho vay của công ty chứng khoán**:
1. Câu đầu: tổng cho vay quý gần nhất, số công ty, có phải mức cao nhất từ 2021 không; tỷ lệ trên vốn chủ cạnh mức cao nhất từ 2021.
2. Bảng theo quý, mới nhất ở trên, hiện 8 quý, phần còn lại thu gọn: cho vay; cho vay ÷ vốn chủ (chỉ các công ty có cả hai số); đổi so với quý trước (chỉ các công ty có số ở cả hai quý); VN-Index đổi trong quý; số công ty.
3. Hai hình đường riêng: cho vay, và cho vay ÷ vốn chủ.
4. Quý chưa đủ: các công ty đã có số phải chiếm từ 90% dư nợ quý trước thì quý đó mới thành quý gần nhất. Chưa đủ thì ghi "Quý …: mới có N công ty, chưa tính".
5. Chú thích: số chỉ có vào cuối quý nên không cho biết áp lực bán giải chấp của từng phiên; từ 2021 mới có một đợt giảm mạnh (năm 2022) nên không rút ra quy tắc.
6. Các đợt giảm sâu (chủ sở hữu chọn thêm 01/01/2027): câu "Chưa thấy tỷ lệ … cao báo trước các đợt giảm sâu" kèm ngày đo, số đợt VN-Index giảm từ 15% kể từ 2021 và khoảng tỷ lệ lúc bắt đầu; bảng từng đợt thu gọn. Số tính từ kho mỗi lần xem (`deep_falls`); riêng nhận định là kết quả đo ngày 01/01/2027, đo lại thì sửa câu và ngày.
   - Đợt giảm: từ giá đóng cửa cao nhất xuống từ 15%, kết thúc khi tăng lại 15% từ đáy; đợt chưa kết thúc ghi "thấp nhất đến nay".
   - Tỷ lệ của một quý được coi là đã biết từ 30 ngày sau khi hết quý.
   - Kết quả đo (23 quý): tỷ lệ với mức giảm sâu nhất trong 60, 120, 250 phiên sau không có liên hệ rõ (tương quan hạng −0,15, −0,14, −0,32), và bỏ quý 3/2021 đến quý 3/2022 thì liên hệ 250 phiên mất.

## Lưu và cập nhật
`market/margin_loans.py`, tệp `data/margin-loans.json`, đọc lại mỗi ngày một lần trong lệnh `us-calendar` (cùng chỗ với giá trị khớp lệnh HOSE), hai lần gọi (mỗi dòng một lần). Câu trả lời bị cắt hoặc rỗng thì giữ số đã lưu và báo lỗi như các nguồn khác. Một công ty có hai số khác nhau cho cùng quý thì không lấy số nào, và được đếm.

## Các cách đã cân nhắc
- **A. Cộng từ báo cáo của từng công ty trong một lần gọi (đề xuất).** Đủ cả sàn, có vốn chủ để so.
- B. Chỉ các công ty chứng khoán đang theo dõi: đã có sẵn trong kho nhưng không phải toàn thị trường.
- C. Số margin do báo chí tổng hợp: nhanh hơn vài ngày nhưng không kiểm được từng công ty.

## Không làm
Không cảnh báo Telegram, không nhãn "nguy hiểm", không ước lượng số giữa quý, không đoán phần cho vay doanh nghiệp ("shadow banking" trong bài): nguồn không có số.

## Tôi tự quyết, chủ sở hữu có thể đổi
Bắt đầu từ quý 1/2021; ngưỡng 90% để nhận quý mới; thêm công cụ MCP sau, khi cần.
