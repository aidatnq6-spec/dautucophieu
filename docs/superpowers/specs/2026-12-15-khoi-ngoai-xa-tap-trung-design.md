# Khối ngoại xả tập trung

Ngày: 15/12/2026. Nguồn ý tưởng: CGBA buổi 3 (Long Phan), mục 2.1.

## Mục tiêu

Đầu năm 2021, HPG chiếm khoảng 1/3 tổng giá trị bán ròng của khối ngoại trên thị trường. Theo bài, nguyên nhân là các quỹ theo tiêu chí xanh (ESG) thoái vốn khỏi ngành thép phát thải cao, chứ không phải do kết quả kinh doanh. Khi khối ngoại dồn bán vào một mã như vậy, giá mã đó chịu sức ép riêng.

Ứng dụng đánh dấu mã đang theo dõi nào chiếm phần lớn lượng bán ròng của khối ngoại.

## Cách tính (chủ sở hữu chọn)

- **Khoảng:** 20 phiên mới nhất có số trong kho khối ngoại VNDirect (`data/foreign`). Phiên VNDirect không có số (`thieu`) bị bỏ qua, nên khoảng ngày có thể dài hơn 20 phiên lịch. Giao diện ghi rõ ngày đầu và ngày cuối.
- **Ròng của một mã:** tổng (giá trị mua − giá trị bán) của khối ngoại trong 20 phiên.
- **Mẫu số:** tổng giá trị bán ròng của mọi mã HOSE bị khối ngoại bán ròng trong khoảng đó.
- **Tỷ trọng:** phần bán ròng của mã chia cho mẫu số. Mã được mua ròng thì không có tỷ trọng.
- **Cờ "Khối ngoại xả tập trung":** tỷ trọng từ 10%.

Không tính khi:
- kho có dưới 20 phiên có số: mọi mã ghi thiếu (`foreign_20`);
- VNDirect để trống số của mã ở một phiên trong khoảng (`bo_qua`): mã đó ghi thiếu.

## Hiển thị (chủ sở hữu chọn)

Chỉ ở bảng Dòng tiền & kỹ thuật trên trang Theo dõi:
- thêm bộ lọc nhanh "Khối ngoại xả tập trung (≥ 10% bán ròng 20 phiên)";
- cột Khối ngoại ghi thêm tỷ trọng khi mã bị gắn cờ;
- một dòng chú thích ghi khoảng 20 phiên và tổng bán ròng.

Không thêm vào bản tin Telegram.

## Số khi làm

20 phiên từ 13/11 đến 14/12/2026: khối ngoại bán ròng tổng khoảng 16.420 tỷ.
- Toàn sàn có 3 mã từ 10%, mã lớn nhất chiếm 32,6%.
- Trong các mã đang theo dõi có 1 mã từ 10%.
- Trong 13 đoạn 20 phiên không chồng nhau của năm qua có 22 lượt mã đạt ngưỡng, 15 lượt là mã đang theo dõi.

## Công cụ MCP `khoi_ngoai` (chủ sở hữu chọn, 15/12/2026)

Cùng cách tính, nhưng trên khoảng phiên người hỏi chọn (`so_phien`, mặc định 60):
- `tong_ban_rong_gt`: tổng bán ròng của mọi mã bị bán ròng trong khoảng.
- Mỗi mã trong `ban_rong_manh` có `ty_trong_ban_rong`, và `xa_tap_trung` khi tỷ trọng từ 10%.
- Khi hỏi theo mã, `tong` có hai trường trên:
  - mã được mua ròng: `ty_trong_ban_rong` là null, `xa_tap_trung` là false;
  - mã có số bị VNDirect để trống ở một phiên trong khoảng: cả hai trường là null.

Ngưỡng 10% bằng ngưỡng của bảng Dòng tiền: `public_tools.FOREIGN_FOCUS`, có test giữ bằng `domain/flow_board.FOCUS` vì máy chủ MCP không import mã `domain`.

Khoảng phiên của MCP theo lịch HOSE, tính cả phiên VNDirect thiếu số. Bảng Dòng tiền lấy 20 phiên có số. Vì vậy hai nơi có thể lệch đôi chút: ngày 15/12/2026 mã lớn nhất là 32,47% trên MCP với 20 phiên, 32,6% trên bảng.
