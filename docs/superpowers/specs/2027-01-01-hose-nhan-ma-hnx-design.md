# HOSE sau khi nhận 299 mã từ HNX (01/01/2027, chủ sở hữu duyệt cách A, 01/01/2027)

Bước 1/3 của kaizen từ bài "Chứng khoán về đáy 1 năm" (25/12/2026). Bước 2 (dư nợ margin toàn thị trường) và bước 3 (VN-Index ở đáy 1 năm) có spec và nhánh riêng.

## Vì sao
- VNDirect ghi 299 mã có ngày niêm yết HOSE 28/12/2026, thêm một mã ngày 31/12/2026: HOSE nay có 712 mã. `data/hose-listing.json` (lấy 27/12/2026) có 412 mã, không mã nào rời đi.
- Danh sách chỉ làm mới sau 7 ngày, nên từ 28/12 các số đếm mã HOSE của Bản tin thiếu các mã mới.
- Khi danh sách tự làm mới (sau 08:36 ngày 03/01/2027), kho giá tải trọn chuỗi của các mã mới từ 2013. Kho không giữ tên sàn, nên giá thời ở HNX sẽ bị tính như giá HOSE trong mọi số của cả sàn.

## Mục tiêu
- Số của cả sàn HOSE chỉ tính một mã từ ngày mã đó vào HOSE. Các số đã đo trước 28/12/2026 giữ nguyên.
- Người xem biết chỗ nào đang so hai phạm vi khác nhau.

## Không làm
- Không tính lại quá khứ của các mã chuyển sàn trước 28/12/2026 (ví dụ ACB): giữ như đang có.
- Không cắt giá ở trang của từng mã, Xu hướng, Kiểm tra trước khi mua, Nhật ký: ở đó vẫn dùng trọn chuỗi.
- Không tự thêm mã nào vào danh sách theo dõi.

## Các cách đã cân nhắc
- **A. Tính từ ngày vào HOSE (đề xuất).** Đúng với sàn của từng thời điểm, số cũ không đổi. Đổi lại, mã mới cần 20 phiên để vào so sánh 20 phiên và 50 phiên để vào đường trung bình 50 phiên.
- B. Bỏ hẳn các mã mới. Đơn giản nhất, nhưng từ 28/12 không còn là cả sàn HOSE.
- C. Coi như các mã này luôn ở HOSE. Không phải sửa gì, nhưng đổi mọi số đã đo từ 2013 và sai với VN-Index thời đó.

## Hành vi
1. **Danh sách.** `listing` có thêm `joined`: mã → ngày niêm yết của VNDirect, chỉ cho mã có ngày từ 28/12/2026. Danh sách thiếu `joined` (bản cũ) thì được lấy lại ngay. Làm mới sau 1 ngày thay vì 7 ngày, để mã mới lên sàn không bị thiếu cả tuần; lỗi nguồn thì vẫn dùng bản đã lưu.
2. **Cắt giá ở một chỗ.** Một hàm đọc chung bỏ giá trước ngày `joined`. Dùng cho: Độ rộng thị trường, VN-Index khi bỏ nhóm Vingroup, Tương quan ngành với VN-Index, Đồng hồ đầu tư, Cổ phiếu theo pha, và các công cụ MCP đọc cùng kho giá theo ngành. Mã không có giá đầu kỳ thì không tính và được đếm, như quy định sẵn có.
3. **Rẻ như 2022, nhưng khác gì?** Cột hôm nay được so với các đáy cũ, nên khối này tính trên cùng nhóm mã ở mọi cột: bỏ các mã trong `joined`, và ghi số mã đã bỏ.
4. **P/E, P/B tự tính của chỉ số** (`index-history-build`, các năm trước khi có số VNDirect): bỏ giá trước ngày `joined`.
5. **Ghi chú mốc 28/12/2026**, chỉ hiện khi phép so sánh đi qua ngày này:
   - Bản tin, giá trị giao dịch HOSE so với 20 phiên: "Từ 28/12/2026 HOSE có thêm 299 mã từ HNX, nên phiên trước và sau ngày này không cùng phạm vi." Tin Telegram có cùng câu, bản ngắn.
   - Kịch bản giải ngân P × Q, khi cửa sổ thanh khoản dài còn chứa phiên trước 28/12/2026.
   - Độ rộng thị trường: số mã mới và ngày vào HOSE, trong 250 phiên đầu.
   Số không bị sửa. Không cộng thêm giá trị của HNX vào quá khứ. Ngày 30/12 các mã mới chiếm khoảng 5% giá trị khớp lệnh, ngày 31/12 khoảng 14%.
6. **So sánh ngành.** Mã mới được vào nhóm cùng ngành ngay khi có số, vì đây là so sánh hiện tại.

## Sau khi merge (chạy một lần)
Làm mới danh sách, rồi tải giá, báo cáo và chỉ số của 300 mã mới bằng chính các lệnh 20:00 với giới hạn cao hơn, ngoài giờ các lượt theo lịch. Lịch hằng đêm không đổi. Chỉ in số đếm.

## Kiểm tra
- Test: mã có `joined` không đổi số nào trước ngày đó; 412 mã cũ cho kết quả y như trước; danh sách thiếu `joined` được lấy lại; lỗi nguồn giữ bản cũ; ghi chú hiện và tắt đúng lúc.
- Trước khi merge: so Độ rộng thị trường và VN-Index khi bỏ nhóm Vingroup trước và sau khi có 300 mã mới, trong bộ nhớ, không ghi `data/`. Số đến 25/12/2026 phải giống hệt.

## Tôi tự quyết, chủ sở hữu có thể đổi
Làm mới danh sách mỗi ngày (mục 1); "Rẻ như 2022" bỏ hẳn mã mới (mục 3); chỉ ghi chú, không điều chỉnh giá trị giao dịch (mục 5).
