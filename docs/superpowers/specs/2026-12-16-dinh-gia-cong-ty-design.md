# Định giá công ty: cùng ngành toàn sàn, EV/EBITDA lịch sử, DCF ngược

Ngày: 16/12/2026. Nguồn: CGBA, Module 4, bài 4.1:

- 4.1.2: Định giá theo DCF.
- 4.1.3: Phương pháp so sánh EBITDA Multiples, P/E, P/B.

Các lựa chọn do chủ sở hữu đưa ra ngày 16/12/2026.

## 1. P/E, P/B cùng ngành so với toàn sàn

Thay đổi hành vi của Định giá tham khảo. Chủ sở hữu đã duyệt.

**Trước đây**
- P/E, P/B cùng ngành lấy trung vị của các mã *đang theo dõi* cùng ngành cấp 2.
- Không bỏ outlier.
- Hệ quả: 15/37 mã dùng phương pháp này có dưới 3 mã so sánh, nên phương pháp bị bỏ.

**Nay** (theo bài: chọn tập công ty cùng ngành, lấy trung vị, loại outlier)
- Nhóm so sánh là nhóm của So sánh ngành, gồm mọi mã HOSE cùng nhóm, không tính mã đang xem:
  - doanh nghiệp thường: ICB cấp 4, nếu không đủ thì cấp 3, nếu không đủ thì cấp 2;
  - ngân hàng: các ngân hàng HOSE;
  - công ty chứng khoán: nhóm Dịch vụ đầu tư (ICB cấp 4);
  - bảo hiểm: các mã bảo hiểm HOSE.
- P/E, P/B là số mới nhất VNDirect công bố. Lượt `beta-sync` lấy số này cho mọi mã niêm yết HOSE và lưu trong `data/beta.json`, mục `multiples`. Chỉ dùng số dương.
- **Outlier**: số nằm ngoài rào Tukey, tức thấp hơn Q1 − 1,5 × (Q3 − Q1) hoặc cao hơn Q3 + 1,5 × (Q3 − Q1). Bài lấy ví dụ loại Vietcombank khỏi tập ngân hàng. Khi có dưới 4 số thì không loại số nào.
- Vẫn cần ít nhất 3 mã còn lại. Giá = EPS 4 quý (hoặc giá trị sổ sách mỗi cổ phiếu) × trung vị.
- Phần chi tiết của phương pháp ghi thêm nhóm so sánh và số outlier đã bỏ.

**Đếm ngày 16/12/2026** (56 mã đang theo dõi, cài đặt mặc định, chạy trong bộ nhớ):

| | Trước | Sau |
| :-- | --: | --: |
| Số phương pháp cùng ngành ra được giá | 22 | 37 |
| Rẻ | 23 | 22 |
| Hợp lý | 14 | 20 |
| Đắt | 16 | 14 |
| Chưa đủ dữ liệu | 3 | 0 |

- 13 mã đổi kết luận.
- Tổng cộng 47 outlier bị loại.

## 2. EV/EBITDA lịch sử

Phương pháp mới trong Định giá tham khảo, được tính vào giá hợp lý. Chủ sở hữu đã duyệt.

- **Áp dụng cho**: mọi ngành trừ ngân hàng, chứng khoán và bảo hiểm.
- **Vì sao so với quá khứ của chính mã**: VNDirect không có EV/EBITDA đáng tin của các mã cùng ngành. Bài 4.1.3 cũng có cách này (ví dụ 1: so với chính doanh nghiệp trong quá khứ).
- **EV/EBITDA của mỗi quý** lấy từ Bảng số tài chính:
  - EV = vốn hóa (giá cuối quý × vốn điều lệ ÷ 10.000) + nợ ròng + cổ đông không kiểm soát;
  - EBITDA = LNTT + lãi vay + khấu hao, cộng 4 quý.
- **Trung vị** của 20 quý trước quý mới nhất (5 năm). Cần ít nhất 12 quý.
- **Giá** = (trung vị × EBITDA 4 quý gần nhất − nợ ròng − cổ đông không kiểm soát) ÷ số cổ phiếu của Định giá tham khảo.
- **Khi không tính được thì ghi lý do**:
  - dưới 12 quý;
  - EBITDA 4 quý không dương;
  - thiếu số để tính nợ ròng;
  - nợ ròng lớn hơn EV theo trung vị.
- **Đếm ngày 16/12/2026**:
  - 41/42 mã thường ra giá; 1 mã có EBITDA 4 quý không dương.
  - So với sau bước 1, có 13 mã đổi kết luận.
  - Kết luận sau cả hai bước: 24 rẻ, 22 hợp lý, 10 đắt.
