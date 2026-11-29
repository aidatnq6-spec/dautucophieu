# Ngoại bảng ngân hàng trong Bảng số tài chính — thiết kế

Ngày: 29/11/2026. Đây là bước 1 của kaizen từ bài "Thuyết minh gián tiếp là gì" (khóa Đọc BCTC, phần III). Chủ sở hữu chọn làm lần lượt bước 1 → 4.

## Vì sao

Bài học nêu nợ tiềm tàng và cam kết là thuyết minh gián tiếp. Đây là những nghĩa vụ không nằm trên bảng cân đối nhưng có thể thành nợ thật. Với ngân hàng, phần này là **ngoại bảng**: bảo lãnh, thư tín dụng (L/C), cam kết tín dụng, cam kết hối đoái. Hiện ứng dụng tải mẫu 101 của VNDirect cho ngân hàng (`market/statements.py`, `LAYOUTS["bank"]`) nhưng chưa lấy các dòng này.

## Nguồn (VNDirect `v4/financial_models`, mẫu 101, kiểm 29/11/2026)

Kiểm trên 9 ngân hàng trong kho, cả kỳ năm lẫn kỳ quý. Các dòng có số ở cả 9:

| Mã dòng | Tên VNDirect | Khóa |
|---|---|---|
| 600015 | Nghĩa vụ nợ tiềm ẩn | `offbal_contingent` |
| 600012 | Bảo lãnh vay vốn | `offbal_loan_guarantee` |
| 600014 | Bảo lãnh khác | `offbal_other_guarantee` |
| 600013 | Cam kết trong nghiệp vụ L/C | `offbal_lc` |
| 600018 | Cam kết tín dụng | `offbal_credit` |
| 600144 | Cam kết trong giao dịch hối đoái | `offbal_fx` |
| 660000 | Cam kết khác | `offbal_other` (8 trên 9 ngân hàng ở kỳ năm, 9 trên 9 ở kỳ quý) |

- **Phép cộng đã kiểm:** ở cả 9 ngân hàng, 600015 = 600012 + 600014, và 600144 bằng tổng các phần con của nó.
- **Phép cộng chưa kiểm được:** không kiểm được 600018 có gồm 600013 hay không. Vì vậy ứng dụng **không cộng** các dòng ngoại bảng với nhau.
- **Dòng không dùng:**
  - Các dòng chi tiết như bảo lãnh thanh toán (600125), bảo lãnh dự thầu (600127), thư tín dụng (600129…), cam kết cho vay không hủy ngang (600150) đều bằng 0 hoặc trống.
  - Dòng 600133 "Bảo lãnh tín dụng" trùng số với 600015.

Ví dụ VCB năm 2024, tỷ đồng: nghĩa vụ nợ tiềm ẩn 58.339 (bảo lãnh vay vốn 287 + bảo lãnh khác 58.052), cam kết L/C 49.750, cam kết tín dụng 430.282, cam kết hối đoái 345.715, cam kết khác 34.816.

## Thiết kế

- **Lấy dòng.** `LAYOUTS["bank"]["lines"]` thêm bảy dòng ở bảng trên. `FIN_LINES_VERSION` tăng lên 4, để lần đồng bộ sau đọc lại các ngân hàng.
- **Giữ số 0.** Số 0 của nguồn được giữ nguyên là 0, không đưa vào `zero_missing`. Một ngân hàng có thể thật sự không có cam kết khác.
- **Nhóm mới trong Bảng số tài chính.** Trong khối ngân hàng (`FIN_SCALE["bank"]`), sau "Vốn hoá / Tổng thu nhập hoạt động", thêm nhóm **"Ngoại bảng (nợ tiềm tàng và cam kết)"**. Mỗi dòng là số dư cuối kỳ, không cộng bốn quý:
  - Nghĩa vụ nợ tiềm ẩn (bảo lãnh), gồm hai dòng con thụt lề: Bảo lãnh vay vốn, Bảo lãnh khác
  - Cam kết trong nghiệp vụ L/C
  - Cam kết tín dụng
  - Cam kết trong giao dịch hối đoái
  - Cam kết khác
  - Nghĩa vụ nợ tiềm ẩn / dư nợ cho vay (%)
  - Cam kết tín dụng / dư nợ cho vay (%)
- **Hai tỷ lệ** chia cho `loans_gross` (dư nợ cho vay khách hàng, đã có). Không có dư nợ, hoặc dư nợ không dương, thì để trống.
- **Sau khi merge**, chạy `statements-sync` cho ngân hàng để đọc lại. Chưa đồng bộ lại thì các dòng mới để trống, không đoán số.

## Không làm

- Không cộng các dòng ngoại bảng thành một tổng.
- Không thêm dấu hiệu trong bước này. Dấu hiệu là bước 2, và ngưỡng do chủ sở hữu chọn.
- Không làm cho công ty chứng khoán và bảo hiểm. Mẫu của họ không có dòng nợ tiềm tàng (dòng "bảo lãnh phát hành" là nghiệp vụ kinh doanh).

## Các cách đã cân nhắc

- **Thêm vào khối ngân hàng của Bảng số tài chính.** Chọn cách này, vì nó cùng nguồn và cùng kỳ với các dòng ngân hàng khác.
- **Đặt trong trang Số liệu ngân hàng nhập tay (`bank_figures`).** Bỏ, vì đây là số của nguồn, không phải số chủ sở hữu nhập.
- **Chỉ hiện một tổng ngoại bảng.** Bỏ, vì chưa kiểm được các dòng có chồng lên nhau không.
