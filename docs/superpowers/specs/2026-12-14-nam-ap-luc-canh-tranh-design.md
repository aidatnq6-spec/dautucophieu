# Chấm điểm 5 áp lực cạnh tranh (nhập tay)

Ngày: 14/12/2026. Nguồn ý tưởng: CGBA buổi 1 (Long Phan), mục 5 "Mô hình 5 áp lực cạnh tranh của Michael Porter" và cách chấm của
tệp `1.1.2 Five Forces Model`. Chủ sở hữu chọn làm bước này sau Phân rã ROE và Phân bổ EBIT.

## Mục tiêu

Phân tích ngành để biết ngành có biên lợi nhuận tốt và tăng trưởng dài hạn hay không. Chủ sở hữu tự chấm 5 áp lực cho một ngành;
mọi mã cùng ngành dùng chung phiếu chấm.

## Ngành

Ngành ICB cấp 4 của mã theo danh sách HOSE đã lưu (`data/hose-listing.json`, VNDirect), ví dụ Thép (1757) gồm HPG, HSG, NKG. Mã
không có ngành cấp 4 thì báo, không chấm.

## Phiếu chấm

Năm áp lực, mỗi áp lực một điểm và một dòng lý do (bắt buộc khi đã chấm, tối đa 400 ký tự):

| Khóa | Áp lực | Gợi ý từ bài |
|---|---|---|
| rivalry | Cạnh tranh giữa các đối thủ hiện hữu | mức tập trung ngành, khác biệt hóa, chi phí chuyển đổi |
| new_entrants | Đối thủ tiềm ẩn gia nhập ngành | rào cản gia nhập, lợi thế quy mô, vốn đầu tư cần có |
| substitutes | Sản phẩm thay thế | công nghệ, giải pháp mới thay nhu cầu của ngành |
| buyers | Quyền đàm phán của khách hàng | ít người mua mà mua lớn thì ép được giá |
| suppliers | Quyền đàm phán của nhà cung cấp | mức độc quyền của đầu vào, khả năng tự chủ đầu vào |

Điểm: +1 áp lực thấp (thuận lợi cho biên lợi nhuận), 0 trung bình, −1 cao; để trống là chưa chấm. Một dòng nguồn chung tùy chọn.

## Tổng điểm

Chỉ cộng khi đủ 5 áp lực; thiếu thì ghi áp lực nào chưa chấm, không tính tổng. Mức theo bài: tổng > +2 áp lực thấp, ngành tiềm năng
đầu tư dài hạn; −2 đến +2 cạnh tranh trung bình; < −2 cạnh tranh khốc liệt, dễ bào mòn lợi nhuận.

## Lưu và hiển thị

- Kho cá nhân `settings/five_forces_<mã ICB cấp 4>` (như Sổ ESOP), ghi có phiên bản (`expected_version`). Là ý kiến của chủ sở hữu:
  không vào `data/`, không qua MCP.
- Route `/internal/five-forces/<MÃ>` (GET, PUT), chỉ mã đang theo dõi.
- Trang mã (mục nhập tay, cạnh Sổ ESOP): tên ngành, các mã đang theo dõi cùng ngành (dùng chung phiếu), bảng 5 áp lực, tổng và mức.
