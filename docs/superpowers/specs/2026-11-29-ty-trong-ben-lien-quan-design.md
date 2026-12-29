# Tỷ trọng bên liên quan trên bảng cân đối — thiết kế

Ngày: 29/11/2026. Bước 2 của kaizen từ bài "Giao dịch với bên liên quan và phân tích BCTC" (khóa Đọc BCTC, phần III, case HAG 2021). Bước 1 ở [2026-11-29-lai-suat-ben-lien-quan-design.md](2026-11-29-lai-suat-ben-lien-quan-design.md). Chủ sở hữu chọn ngưỡng 30% vốn chủ ngày 29/11/2026.

## Vì sao

Sổ phải thu bên liên quan cộng phần bên liên quan nhưng không cho biết phần đó lớn cỡ nào so với khoản mục trên bảng cân đối. Ở HAG 2021, gần như toàn bộ cho vay là cho bên liên quan: 6.397 / 6.516 tỷ ngắn hạn, 2.363 / 2.453 tỷ dài hạn. Tổng cho bên liên quan vay bằng 187% vốn chủ.

## Thiết kế

- **Đặt từng phần vào dòng của nó.** Mỗi năm, các dòng bên liên quan (kể cả dòng gộp) được cộng theo loại và kỳ hạn, rồi so với dòng VNDirect của báo cáo năm đó (`data/statements/`):

  | Loại, kỳ hạn | Dòng VNDirect |
  |---|---|
  | Cho vay ngắn hạn / dài hạn | 11345 / 12140 |
  | Phải thu khác ngắn hạn / dài hạn | 11350 / 12180 |
  | Phải thu khách hàng ngắn hạn / dài hạn | 11310 / 12110 |
  | Trả trước người bán ngắn hạn | 11320 (dài hạn không có dòng) |

  - Dòng bên liên quan chưa ghi loại hoặc kỳ hạn thì không đặt, và năm đó ghi tên các dòng đó.
  - Dòng không phải bên liên quan thì không tính.
- **Thông tư 99 (từ 2026):** báo cáo không còn dòng cho vay riêng; khoản cho vay nằm trong đầu tư nắm giữ đến ngày đáo hạn (đính chính 29/12/2026: trước đó ghi nhầm là gộp vào phải thu khác). Khi năm từ 2026 và dòng cho vay của kỳ hạn đó không có trên VNDirect, phần cho vay bên liên quan hiện số nhưng không có dòng để so (`not_split`), không cộng vào phải thu khác. So với vốn chủ thì vẫn tính.
- **Lớn hơn cả dòng** (`over_line`): phần bên liên quan vượt dòng VNDirect quá 0,5 tỷ cho mỗi dòng đã cộng, vì số chép từ thuyết minh thường làm tròn tỷ. Báo là nhập sai số, sai loại, hoặc khác kỳ.
- **Cho bên liên quan vay so với vốn chủ:** tổng các dòng bên liên quan loại cho vay (mọi kỳ hạn) chia vốn chủ sở hữu (14000) cuối năm.
  - Từ **30%** trở lên thì báo `related_lending_high` (chủ sở hữu chọn, cùng ngưỡng với dấu hiệu "Cho vay lớn so với vốn chủ").
  - Vốn chủ âm, hoặc chưa có số, thì ghi rõ và không tính tỷ lệ.
- **API:** mỗi năm thêm `lines`, `unplaced`, `related_lending`. Chỉ đọc, không ghi gì vào `data/`.
- **Web:** bảng "Phần bên liên quan trên bảng cân đối" dưới bảng của từng năm, và hai nhãn mới: "Cho bên liên quan vay lớn so với vốn chủ", "Lớn hơn dòng trên bảng cân đối".

## Không làm

- Không tự chia một dòng gộp thành ngắn hạn hay dài hạn.
- Không lấy số bên liên quan từ đâu khác ngoài phần chủ sở hữu đã nhập.
