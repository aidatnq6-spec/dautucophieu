# Giao dịch với bên liên quan trong năm — thiết kế

Ngày: 29/11/2026. Bước 3 của kaizen từ bài "Giao dịch với bên liên quan và phân tích BCTC" (khóa Đọc BCTC, phần III, case HAG 2021). Bước 1 và 2: [lãi suất](2026-11-29-lai-suat-ben-lien-quan-design.md), [tỷ trọng](2026-11-29-ty-trong-ben-lien-quan-design.md). Chủ sở hữu chọn ngưỡng 10% ngày 29/11/2026.

## Vì sao

Bài học yêu cầu luôn kiểm ba thành tố: bản chất mối quan hệ, **giao dịch phát sinh trong kỳ** và số dư cuối kỳ. Sổ phải thu bên liên quan mới giữ số dư phải thu. Ở HAG 2021, giao dịch với Gia súc LP trong năm gồm:

- bán hàng 390 tỷ, mua hàng 220 tỷ;
- cho vay 1.000 tỷ, cho mượn 131 tỷ;
- mua tài sản 19 tỷ, bán tài sản 1 tỷ;
- ngoài ra còn 138 tỷ phải trả các bên liên quan cuối năm.

## Đã kiểm trên VNDirect (29/11/2026)

HAG 2021 (tỷ đồng): doanh thu thuần 2.097, giá vốn 1.590, tiền chi cho vay (32300) 2.911, tiền thu hồi cho vay (32400) 1.889, doanh thu tài chính 735. Hai dòng lưu chuyển tiền 32300 và 32400 trước đây chưa lưu, nay thêm vào kho báo cáo (`LINES_VERSION` 15).

## Thiết kế

- **Giao dịch của năm** (`dealings`, trong bản ghi năm của Sổ phải thu bên liên quan): mỗi dòng gồm tên bên liên quan, loại, số tiền (tỷ đồng).
  - Các loại: bán hàng/dịch vụ, mua hàng/dịch vụ, cho vay/cho mượn, thu hồi cho vay, mua tài sản, bán tài sản, giao dịch khác, phải trả cuối năm.
  - Một năm có thể chỉ có giao dịch, không có phải thu. Năm đã lưu trước đây không có phần này.
- **So với số VNDirect của năm đó:**

  | Giao dịch | So với |
  |---|---|
  | Bán cho bên liên quan | doanh thu thuần |
  | Mua từ bên liên quan | giá vốn hàng bán |
  | Cho bên liên quan vay, cho mượn | tiền chi cho vay trong năm |
  | Thu hồi cho vay từ bên liên quan | tiền thu hồi cho vay trong năm |

- **Lãi cho bên liên quan vay** lấy từ dòng "trong đó: cho bên liên quan vay" của khối Doanh thu tài chính theo loại (Thuyết minh TSCĐ nhập tay), không nhập lại. Số này đặt cạnh doanh thu tài chính.
- **Phải trả cuối năm:** cộng phần phải trả, rồi lấy phải thu bên liên quan trừ phải trả để ra phải thu ròng.
- **Mua bán lớn với bên liên quan** (`related_trade_high`): bán từ 10% doanh thu thuần, hoặc mua từ 10% giá vốn (chủ sở hữu chọn; cùng mốc 10% mà IFRS 8 dùng cho khách hàng lớn). Kèm câu hỏi về giá giao dịch.
- **Thiếu số VNDirect** của năm thì vẫn hiện số đã nhập, ghi "chưa có … của năm này trong kho".
- **Sau khi merge:** chạy `statements-sync --all` để kho có hai dòng tiền mới.

## Không làm

- Không gắn nhãn cho cho vay, mua bán tài sản: số dư cho vay đã có nhãn ở bước 2, mua bán tài sản thường nhỏ và khó có mốc so.
- Không lấy giao dịch từ đâu khác ngoài phần chủ sở hữu đã nhập.
