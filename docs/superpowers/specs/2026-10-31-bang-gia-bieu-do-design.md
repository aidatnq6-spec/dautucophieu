# Bảng giá và biểu đồ trên Xu hướng (31/10/2026)

Chủ sở hữu muốn bảng giá hiện tại của chỉ số và mã, kèm biểu đồ nến, tương tự TradingView/FireAnt. Bước 1 (đã đồng ý): danh sách giá
trong phiên bên phải, bấm một dòng mở biểu đồ nến ngày hoặc 1 giờ có MACD và RSI. Công cụ vẽ để bước sau.

## Nguồn (Vnstock gói Cộng đồng, đã kiểm tra 31/10/2026)
- Cổ phiếu: `Trading(source="VCI").price_board(...)`, cả danh sách theo dõi trong một lượt gọi: giá khớp, tham chiếu, trần, sàn, cao, thấp,
  khối lượng (đồng; hiện bằng nghìn đồng như bảng giá sàn).
- Chỉ số: bảng giá không trả VNINDEX/VN30; dùng nến 1 phút 7 ngày gần nhất: nến cuối là mức hiện tại, nến cuối của phiên trước là tham chiếu.
- Nến: `ohlcv(interval="1D")` 10 năm (gói Cộng đồng trả từ khoảng 2018), `ohlcv(interval="1H")` 1 năm (nguồn trả khoảng 1.000 nến).

## Quy tắc
- Mã chưa khớp trong phiên: không có giá, không lấy tham chiếu thay giá.
- Bảng giá đệm trong bộ nhớ 15 giây trong phiên (9:00–15:00, thứ 2–6, giờ Hà Nội), 5 phút ngoài phiên; trình duyệt hỏi lại 20 giây/5 phút
  và dừng khi tab bị ẩn. Giới hạn nguồn 60 lượt/phút.
- Nến lưu `data/chart/<MÃ>-<khung>.json`: ngày làm mới 10 phút trong phiên / 6 giờ ngoài phiên; 1 giờ là 2 phút / 1 giờ. Nguồn lỗi thì hiện
  bản đã lưu kèm ngày đọc; không có bản lưu thì ghi lý do. Dòng nến sai (cao < mở/đóng…) bị bỏ, không sửa.
- Chỉ mã trong danh sách theo dõi và VNINDEX, VN30.
- MACD (12, 26, 9) và RSI (14) tính như TradingView (cùng hàm của bảng Xu hướng).
- Màu theo quy ước sàn: tím trần, xanh lơ sàn, vàng tham chiếu, xanh lá tăng, đỏ giảm.
- Biểu đồ dùng Lightweight Charts 5.2.1 (TradingView, Apache-2.0); giữ logo ghi công mặc định của thư viện.
- Proxy web không chuyển chuỗi truy vấn, nên khung nằm trong đường dẫn: `/internal/trend/chart/<MÃ>/<1D|1H>`.

## Bổ sung: Vĩ mô trên bảng giá (31/10/2026)
- Nhóm "Vĩ mô" giữa Chỉ số và Cổ phiếu: DXY, US10Y, VN10Y, Vàng, Dầu WTI, Bitcoin.
- Bitcoin và Vàng (PAXG) đọc tức thời từ thống kê công khai của Coinbase (`/products/<cặp>/stats`), so với giá 24 giờ trước; nguồn lỗi thì
  dùng giá đóng cửa đã lưu. Các biến khác: giá đóng cửa gần nhất đã lưu (trend-sources; VN10Y từ kho vĩ mô) so với phiên trước, ghi ngày.
- Một điểm duy nhất thì không có thay đổi; không có chuỗi thì "Chưa có số". Lợi suất: thay đổi bằng điểm phần trăm.
- Biểu đồ của biến vĩ mô là đường giá đóng cửa (nguồn không có mở/cao/thấp) kèm MACD/RSI; khung 1 giờ chỉ cho Bitcoin và Vàng.

## Bổ sung: giá chạy ngoài giờ và nến đang mở (31/10/2026)
- Trình duyệt hỏi bảng giá mỗi 20 giây ở mọi giờ (dừng khi tab ẩn). Máy chủ giữ cổ phiếu/chỉ số 15 giây trong phiên, 5 phút ngoài phiên;
  dòng Vĩ mô có bộ đệm riêng 15 giây ở mọi giờ, nên Bitcoin và vàng chạy cả cuối tuần (Coinbase: 2 lượt mỗi 15 giây).
- Nến đang mở trên biểu đồ (cùng ngày/cùng giờ với giá mới) nhận giá của bảng giá: giá đóng cửa mới, cao/thấp nới theo giá đó, giá mở giữ nguyên.
  Khi giá thuộc nến mới chưa có trong dữ liệu, không tự tạo nến (không đoán giá mở/cao/thấp); biểu đồ đọc lại nguồn, tối đa mỗi 2 phút.
- MACD và RSI cập nhật khi đọc lại nguồn, không tính lại theo từng giá.

## Bổ sung: công cụ vẽ trên biểu đồ (01/11/2026)
Chủ sở hữu chọn "làm luôn", không qua hỏi đáp; các lựa chọn dưới đây là quyết định của người làm, chủ sở hữu duyệt khi xem PR.
- Thanh công cụ trên biểu đồ: **Con trỏ** (mặc định, không vẽ), **Đường ngang** (một lần bấm), **Đường xu hướng** (bấm hai điểm),
  **Xóa hết** cho mã đang xem. Esc hoặc bấm lại công cụ thì hủy điểm đầu đang chờ.
- Chỉ vẽ trên khung giá (khung trên cùng), không vẽ trên MACD/RSI. Điểm bấm bám theo nến (thời gian của nến gần nhất), giá lấy đúng
  vị trí con trỏ trên trục giá, làm tròn 2 chữ số. Không bám tự động vào giá mở/cao/thấp/đóng.
- Đường ngang là một mức giá: hiện ở cả hai khung (Ngày và 1 giờ), có nhãn trên trục giá. Đường xu hướng nối hai điểm (thời gian, giá)
  và chỉ hiện ở khung đã vẽ, vì thời gian nến ngày và nến giờ khác nhau; không kéo dài quá hai điểm.
- Danh sách hình vẽ dưới biểu đồ, mỗi dòng có Xóa (sửa = xóa rồi vẽ lại). Mã vĩ mô (đường giá đóng cửa) cũng vẽ được.
- Lưu ở kho cá nhân (`settings/chart_drawings`), như Cảnh báo giá: có phiên bản chống ghi đè, tối đa 200 hình. Chỉ mã trong danh sách
  theo dõi, VNINDEX, VN30 và các biến Vĩ mô của bảng giá. Hình vẽ không gửi đi đâu, không vào bản tin, không phải cảnh báo.
- Đây là công cụ ghi chú của chủ sở hữu; phần mềm không tự vẽ hỗ trợ/kháng cự hay đường xu hướng nào.

## Bổ sung: vẽ bằng cách kéo; khung tuần và tháng (01/11/2026)
Chủ sở hữu thấy thao tác vẽ khó, muốn kéo để vẽ, và muốn thêm khung 1 tuần, 1 tháng.
- Vẽ bằng cách kéo, thay cho bấm hai lần: đang cầm công cụ thì nhấn giữ trên khung giá, kéo, thả. Đường xu hướng nối điểm nhấn và điểm thả
  (thả trên cùng nến thì không vẽ); đường ngang đặt ở mức giá lúc thả (bấm một lần cũng được). Trong lúc kéo có đường nháp nét đứt chạy theo
  con trỏ; Esc hủy. Khi đang cầm công cụ, biểu đồ tạm không cuộn/thu phóng. Vẽ xong tự trở về Con trỏ.
- Khung Tuần và Tháng gộp từ nến ngày đã lưu (không gọi thêm nguồn): giá mở của ngày đầu kỳ, cao nhất, thấp nhất, giá đóng của ngày cuối kỳ,
  khối lượng cộng dồn; tuần tính từ thứ Hai, tháng từ ngày 1. Biến Vĩ mô lấy giá đóng cửa cuối kỳ. MACD và RSI tính lại trên giá đóng của
  khung đó. Kỳ cuối là kỳ đang chạy và nhận giá của bảng giá như nến ngày. Nến ngày chỉ có từ khoảng 2018 nên khung tháng có khoảng 100 nến.
- Đường ngang hiện ở mọi khung; đường xu hướng chỉ ở khung đã vẽ (bốn khung: 1 giờ, Ngày, Tuần, Tháng).

## Nến 1 giờ từ VNDirect (chủ sở hữu chọn 29/12/2026, `feat/nen-1-gio-vndirect`)
- Từ khi bỏ Vnstock, khung 1 giờ của cổ phiếu và chỉ số đứng ở bản lưu cũ (VN-Index: 31/10/2026). Nay đọc máy chủ biểu đồ công khai của VNDirect (`dchart-api.vndirect.com.vn`, không có robots.txt).
- Nguồn giữ khoảng 6 tháng, cộng vài phiên lẻ cuối quý còn ở thang giá trước cổ tức: chỉ lấy đoạn liên tục mới nhất (đứt quãng quá 15 ngày thì cắt).
- Từng phiên phải nằm trong nến ngày đã điều chỉnh (sai lệch tối đa 0,5%); phiên lệch hoặc không có nến ngày thì bỏ cả phiên và nêu ngày dưới biểu đồ. Phiên hôm nay chưa xét vì nến ngày chưa chốt. Đo 29/12/2026: từ 29/06/2026
  không phiên nào của 100 mã VN100 bị lệch. Chỉ số không điều chỉnh cổ tức nên không xét (có vài phiên râu nến giờ dài hơn nến ngày 0,5% đến 1,1%, giá đóng cửa vẫn khớp).
- Nến cuối ngày có khi thiếu lệnh khớp đóng cửa, nên giá đóng cửa có thể khác giá chính thức (189 trong 13.000 phiên lệch trên 1%, gồm cả các phiên lẻ cũ); dưới biểu đồ có nói.
- Bảng Xu hướng (cột 1 giờ, 4 giờ của cổ phiếu) dùng nguồn này từ 29/12/2026 qua kho riêng `data/hours/` (spec 2026-10-25-xu-huong-design.md, mục Kho nến giờ).

## Ba dòng cho khung 1 giờ (chủ sở hữu chọn 30/12/2026, `feat/dong-khung-1-gio`)
- Khung 1 giờ trước đây chỉ có giá, MACD, RSI, kênh và hình vẽ. Nay thêm Đường trung bình (MA20, 50, 200 nến giờ), Phân kỳ MACD, RSI kèm mốc Confirm, và Ba đường đồng pha. Cùng cách tính với khung Ngày, mỗi nến giờ thay cho một phiên; dùng chung các nút Vẽ trên biểu đồ.
- Khung này **chưa có số đo** (trừ Phân kỳ, xem mục dưới): VNDirect chỉ giữ khoảng 6 tháng nến giờ. Mọi dòng đều ghi "chưa đo cho khung 1 giờ", không dùng lại số đo của nến ngày, không có câu "vào sớm".
- Đỉnh, đáy của Phân kỳ dùng mức đảo chiều 3,5% (`HOUR_TURN`): 10% của khung Ngày cho 3,0 điểm xoay trên 100 nến ở VN100, còn ở nến giờ chỉ 0,5; mức 3% cho 3,8 và 4% cho 2,3. Theo dõi trong 120 nến.
- Chỉ tính nến đã xong đủ một giờ; đọc sau khi biểu đồ đã tải để dùng chung một lần đọc nguồn, và đọc lại khi có nến giờ mới.
- `GET /internal/trend/averages/{mã}/1H`, `/divergence/{mã}/1H`, `/hour-phase/{mã}`.
- Không làm ở khung này: Nhịp chỉnh, Nhịp hồi, Đường cổ, Đỉnh đáy, Kênh Donchian, đếm sóng, nhắc Telegram theo các dòng này.

## Số đo Phân kỳ MACD, RSI trên nến giờ (chủ sở hữu yêu cầu 30/12/2026, `feat/do-phan-ky-1-gio`)
- Đo bằng đúng cách tính của dòng Phân kỳ (đảo chiều 3,5%, theo dõi 120 nến) trên nến giờ VNDirect của 100 mã VN100 từ 29/06 đến 30/12/2026. Phần hơn kém VN-Index sau 20 và 60 nến giờ, so với mọi lúc khác trong cùng đợt, chia đợt từ 20 điểm bắt đầu; bỏ 60 nến đầu.

| Loại | Lần | 20 nến | 60 nến |
|---|---|---|---|
| MACD ở đỉnh; đã qua Confirm | 89; 71 | +0,4; +0,1 | +0,4; −0,1 |
| MACD ở đáy; đã qua Confirm | 203; 110 | −0,6; +0,5 | +0,8; +3,9 |
| RSI ở đỉnh; đã qua Confirm | 77; 57 | +0,2; +0,2 | +0,4; −0,8 |
| RSI ở đáy; đã qua Confirm | 173; 97 | −0,4; +0,6 | +0,3; +1,5 |

- Không phép so nào trong 16 là rõ (nhiều nhất 1 trong 20 cách chia); so riêng với lúc cùng trạng thái (trên hay dưới trung bình 50 nến, 20 nến qua tăng hay giảm) cũng vậy. Mức đảo chiều 3%, 4%, 5% cũng không.
- MACD ở đáy đã qua Confirm hơn 3,9 điểm % sau 60 nến nhưng chỉ có khoảng 10 đợt tách nhau, nên chưa kết luận được; đáng đo lại khi có thêm dữ liệu.
- Trước Confirm đã có đáy mới, đỉnh mới (trong các lần đã ngã ngũ): MACD ở đáy 51% của 187, ở đỉnh 33% của 86; RSI ở đáy 48% của 155, ở đỉnh 32% của 73. Câu "vào sớm" nay có ở khung này.
- Số ghi cố định trong `price-divergence.tsx`. Đường trung bình và Ba đường đồng pha ở khung 1 giờ vẫn chưa đo. Chỉ số vẫn ghi chưa đo.
