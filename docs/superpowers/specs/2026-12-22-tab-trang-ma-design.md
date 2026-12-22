# Trang mã chia 7 tab

Chủ sở hữu (22/12/2026): trang theo dõi từng mã (`/research/<MÃ>`) dài, nhiều chữ; đồng ý chia thành 7 tab theo câu hỏi khi xem mã. Spec này
chờ chủ sở hữu duyệt trước khi làm.

## Vì sao
- Trang hiện có khoảng 35 khối xếp dọc (StockProfile, rồi Giả định định giá và nguồn, Nguồn và bằng chứng của ResearchEntity); dãy nút
  nhảy mục (PageJumps, đọc mọi `h2`) dài 4 hàng; muốn xem khối cuối phải cuộn qua nhiều màn hình.
- Mọi khối tải số ngay khi mở trang (mỗi khối một lần gọi API), dù chỉ xem một hai khối.

## Bố cục
- Luôn ở trên, ngoài tab: tiêu đề mã và dòng hồ sơ (ResearchEntity), Thông tin nhanh (giá, thay đổi, cao/thấp 52 tuần, vốn hoá, số cổ phiếu,
  KLGD), rồi thanh tab.
- Thanh tab: 7 tab và tab "Tất cả" ở cuối. Tab không có khối nào (mã ngoài danh sách theo dõi; ngân hàng, chứng khoán, bảo hiểm thiếu khối)
  thì ẩn. Mặc định là Tổng quan.

| Tab (đường dẫn) | Khối, theo thứ tự |
|---|---|
| Tổng quan (`#tong-quan`) | Nút Trang luận điểm 1 trang để in; Định giá tham khảo (nhãn rẻ/đắt, giá hợp lý, các phương pháp); dòng tóm tắt Chất lượng báo cáo (điểm, mức, số dấu hiệu bật, liên kết sang tab Thuyết minh & rủi ro); Kịch bản và chỉ báo luận điểm (`#kich-ban-chi-bao`) |
| Tài chính (`#tai-chinh`) | Bảng số tài chính (kèm Kế hoạch năm); Vì sao lợi nhuận quý thay đổi; Bảng cân đối rút gọn; Báo cáo bộ phận; Số liệu vận hành; Số liệu ngân hàng; Dự án và điểm rơi lợi nhuận; Thuyết minh TSCĐ (nhập tay) |
| Thuyết minh & rủi ro (`#rui-ro`) | Chất lượng báo cáo đầy đủ (chuyển ra từ Định giá tham khảo); Bảng đèn chỉ báo sớm; Nợ vay ròng; Tiền và chênh lệch lãi suất; Phải thu; Tồn kho; Tiền khách trả trước; Số đã công bố bị sửa; Phải thu bên liên quan; Thuyết minh gián tiếp; Sổ cam kết và nợ tiềm tàng |
| Ngành (`#nganh`) | So sánh cùng ngành (`#so-sanh-cung-nganh`); 5 áp lực cạnh tranh; Nhận định về ngành |
| Định giá (`#dinh-gia`) | Chi phí vốn và bội số (CAPM và biểu đồ bội số, chuyển ra từ Định giá tham khảo); Định giá dự phóng; Giả định định giá và nguồn; Phản ứng giá sau báo cáo; Lịch sử cổ tức |
| Cổ đông & sự kiện (`#co-dong`) | Cổ đông lớn và ban lãnh đạo; Giao dịch nội bộ và cổ đông lớn; Sổ ESOP; Qua quỹ bạn giữ; Sự kiện |
| Tài liệu & AI (`#tai-lieu`) | Hỏi AI về tài liệu; Nguồn và bằng chứng |
| Tất cả (`#tat-ca`) | Mọi khối như trang hiện nay, cùng thứ tự (để tìm chữ trên cả trang bằng Ctrl+F) |

Khác bảng đề xuất trong trò chuyện: Kịch bản và chỉ báo luận điểm chỉ ở Tổng quan (bảng đề xuất ghi ở cả Tổng quan và Tài liệu & AI); các
khối có trên trang nhưng bảng đề xuất chưa kể (Kế hoạch năm, Vì sao lợi nhuận quý thay đổi, Nợ vay ròng, Tiền và chênh lệch lãi suất, Phải
thu, Tồn kho, Tiền khách trả trước, Số đã công bố bị sửa, Số liệu ngân hàng, Dự án và điểm rơi lợi nhuận, Thuyết minh TSCĐ, CAPM, biểu đồ
bội số) được xếp như trên.

## Hành vi
- Đường dẫn: tab đang mở nằm ở hash (`/research/SSI#tai-chinh`); bấm tab thì đổi hash (có mục trong lịch sử, nút Back quay tab trước); mở
  link có hash thì vào đúng tab. Hash là id của một khối (`#so-sanh-cung-nganh`, `#kich-ban-chi-bao`) thì mở tab chứa khối đó rồi cuộn tới.
  Hash lạ thì về Tổng quan.
- Chỉ dựng khối của tab đang mở: khối của tab khác không gọi API cho tới khi tab được mở; mở lại tab đã xem thì tải lại như hiện nay. Tab
  "Tất cả" dựng mọi khối.
- Dãy nút nhảy mục (PageJumps) chỉ liệt kê `h2` của tab đang mở (đã bỏ khối bị ẩn); ít hơn 3 mục thì không hiện như hiện nay.
- Bàn phím và trình đọc màn hình: mẫu tab của WAI-ARIA (`role="tablist"`, `tab`, `tabpanel`, `aria-selected`, `aria-controls`; mũi tên
  trái phải chuyển tab, Home/End về đầu cuối); màn hình hẹp thì thanh tab cuộn ngang trong chính nó, trang không cuộn ngang.
- Tóm tắt Chất lượng báo cáo ở Tổng quan dùng số đã có trong định giá (không thêm API); bấm thì mở tab Thuyết minh & rủi ro.
- Không đổi số, nội dung hay API của khối nào; chỉ đổi chỗ đặt.

## Kiểm thử
- Đơn vị (vitest): hash → tab (tên tab, id khối, hash lạ), ẩn tab trống, danh sách khối từng tab.
- Trình duyệt (Playwright): mở mặc định là Tổng quan; bấm tab đổi hash và khối; Back quay tab trước; `#so-sanh-cung-nganh` mở tab Ngành;
  khối tab khác không gọi API trước khi mở tab; Tất cả có mọi khối; không cuộn ngang ở 390px và 1440px. Các spec hiện tìm khối trên trang
  dài (stock-profile, fixed-asset-notes, profit-bridge, thesis-model, page-jumps, research, no-sideways-scroll) mở đúng tab trước khi tìm.

## Chia việc
1. Khung tab, cách chia và đường dẫn: mọi khối vẫn dựng nhưng chỉ hiện tab đang mở; sửa các spec trình duyệt.
2. Chỉ dựng khối của tab đang mở (tải khi mở tab), tóm tắt Chất lượng báo cáo ở Tổng quan, tách CAPM và biểu đồ bội số sang tab Định giá.
