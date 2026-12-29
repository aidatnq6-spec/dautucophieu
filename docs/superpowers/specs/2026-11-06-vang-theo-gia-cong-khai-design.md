# Vàng theo số chỉ × giá vàng công khai (06/11/2026)

Việc sau thứ ba của [Sổ tài sản](2026-11-05-so-tien-gui-design.md), làm giống [chứng chỉ quỹ theo NAV](2026-11-06-ccq-theo-nav-design.md).
Chủ sở hữu chọn (06/11/2026): bảng Vàng giống bảng Trái phiếu và chứng chỉ quỹ, "Số chỉ" thay cho "Số đơn vị"; mỗi dòng tự chọn loại giá;
giá trị theo giá **mua vào** (số tiền thực nhận nếu bán lại); nguồn **Phú Quý**.

## Nguồn giá
- **Phú Quý** (bảng giá trên trang chủ phuquygroup.vn): mọi loại (Vàng miếng SJC, Nhẫn tròn Phú Quý 999.9, vàng trang sức 999.9/999/99/98,
  vàng phi SJC…), giá mua vào và bán ra theo chỉ, kèm giờ cập nhật. phuquygroup.vn không có robots.txt (404: không giới hạn, RFC 9309) và
  không chặn bot (kiểm tra 06/11/2026). Đọc từ HTML: tiêu đề cột phải ghi "(VNĐ/Chỉ)", đổi đơn vị thì không lưu. Bỏ các dòng bạc.
- Không dùng: SJC (dịch vụ giá nằm sau lớp chặn bot Cloudflare: chương trình bị trả 403, không lách), PNJ (API cần token), Bảo Tín Minh Châu
  (api.btmc.vn chặn mọi đường dẫn). Vàng hãng khác (ví dụ nhẫn PNJ) tính theo loại Phú Quý mà chủ sở hữu chọn: trang ghi rõ "giá Phú Quý",
  là giá tham chiếu.

## Đồng bộ
- Lệnh `gold-price-sync` mỗi lượt sau giờ đóng cửa; lưu `data/gold-price.json` (loại, mua vào, bán ra theo chỉ, giờ cập nhật, nguồn). Trang
  lỗi, rỗng hoặc đổi đơn vị thì giữ bản cũ.

## Ngọc Thịnh (chủ sở hữu duyệt 29/12/2026)
- Thêm bảng giá trên trang chủ ngocthinh-jewelry.vn (robots.txt cho đọc trang chủ, kiểm tra 29/12/2026): các loại vàng, mua vào và bán ra
  theo chỉ, giờ "CẬP NHẬT LÚC". Tên loại có tiền tố "Ngọc Thịnh: ". Lưu riêng `data/gold-price-ngoc-thinh.json`; đổi đơn vị, đổi thứ tự
  cột hoặc trang rỗng thì giữ bản cũ và báo lỗi. Hai nguồn đọc riêng: một nguồn lỗi không làm mất giá nguồn kia, nhưng bước
  `gold-price-sync` ghi lỗi kèm tên nguồn. Bỏ dòng bạc.
- Mỗi loại dùng giờ của chính bảng giá đó để ghi giờ và để biết giá đã cũ. Dòng vàng đang có không bị đổi loại giá.
- Từ ngày này lưu cả giá bán ra từng ngày của hai nguồn (`data/gold-price-sell-history.json`); trước đó chỉ có giá mua vào.

## Giá vàng theo ngày (Vĩ mô, tab Tỷ giá & vàng; chủ sở hữu duyệt 29/12/2026)
- Biểu đồ mua vào và bán ra của một loại, chọn 7 ngày, 30 ngày, 1 năm hoặc Tất cả (tính lùi từ ngày mới nhất đã lưu); trục ngang là ngày thật,
  quá 7 ngày không có giá thì đường bị ngắt, không nối qua. Vàng miếng SJC (CafeF, đổi từ lượng sang chỉ) có từ 02/2025; các loại khác có từ
  ngày bắt đầu lưu, ngày chưa lưu giá bán ra thì chỉ có đường mua vào.
- Bảng mọi loại: mua vào, bán ra, chênh lệch chia giá mua vào, thay đổi của giá mua vào so với ngày đã lưu liền trước (luôn ghi ngày đó).
- Giữ bao lâu thì hòa vốn: mua vàng miếng SJC ở giá bán ra mỗi ngày từ 02/2025, bán lại ở giá mua vào đúng 30, 90, 180, 365 ngày sau; tỷ lệ hòa
  vốn, trung vị và số khoảng không chồng lấn (dưới 5 ghi "rất ít"). Ngày sau không có giá thì lần mua đó không được tính.
- Không có biểu đồ cao/thấp trong ngày: ứng dụng chỉ đọc vài lượt mỗi ngày.

## Sổ tài sản
- Bảng Vàng có thêm **Loại giá** (chọn trong bảng Phú Quý) và **Số chỉ** (lớn hơn 0, tối đa 2 chữ số thập phân); có cả hai hoặc không có ô
  nào. Ô số tiền đổi tên **Vốn đã mua (đ)**.
- Có cả hai: giá trị hiện tại = số chỉ × giá mua vào/chỉ, làm tròn đến đồng, kèm chênh lệch so với vốn đã mua và "giá Phú Quý mua vào
  <x> đ/chỉ lúc hh:mm dd/mm/yyyy". Giá cũ hơn 3 ngày ghi "giá đã cũ". Loại không còn trong bảng: tính bằng vốn đã mua và ghi rõ.
- Giá hòa vốn (29/12/2026): vốn đã mua ÷ số chỉ, làm tròn lên đến đồng, và giá mua vào hôm nay còn cần tăng bao nhiêu hoặc đã cao hơn bao nhiêu.
- Tháp tài sản dùng giá trị này cho lớp Vàng.
