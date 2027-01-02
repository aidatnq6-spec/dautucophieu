# Thiết kế: "Chuỗi giá trị" trong trang Thị trường & Ngành

Ngày: 30/10/2026 · Trạng thái: chờ chủ sở hữu duyệt

## Mục đích

Với mỗi ngành, chủ sở hữu muốn nhìn một sơ đồ trả lời được bốn câu hỏi:

1. **Đầu vào** của ngành là gì (nguyên liệu, chi phí chính)?
2. **Trung gian** là gì (chế biến, phân phối)?
3. **Đầu ra** là gì (sản phẩm, ai mua)?
4. **Yếu tố vĩ mô** nào tác động lên đầu vào và đầu ra, và hiện tại vĩ mô đang **tốt hay xấu** cho ngành?

Ví dụ ngành xi măng: than chiếm khoảng 35–40% giá thành sản xuất (ACBS, báo cáo HT1 ngày 28/10/2026, trang 1). Giá than tăng là xấu cho đầu vào. Lãi suất giảm hỗ trợ cầu nhà ở, tức tốt cho đầu ra.

Hiện ứng dụng đã có các mảnh rời: 17 chỉ số vĩ mô đã lưu, "Chuỗi tác động vĩ mô" trên trang Vĩ mô đọc chiều đi một tháng của từng chỉ số, và trang Nhận định có các ý "ngành hưởng lợi / bất lợi" lấy từ báo cáo. Chưa có chỗ nào nối vĩ mô với cấu trúc của từng ngành.

## Quyết định của chủ sở hữu

- **Nội dung chuỗi lấy từ báo cáo công khai.** Mỗi mục có trích dẫn nguồn.
- **Mỗi ngành phải có đủ chuỗi ngay từ đầu** (cách A). Nội dung được **soạn sẵn khi làm tính năng**, từ báo cáo và tài liệu công khai, rồi chủ sở hữu duyệt. Không chờ pipeline AI đọc dần.
- **Trình bày kiểu C:**
  - đầu mục là các thẻ, mỗi ngành một thẻ, kèm thanh tốt/xấu của vĩ mô hiện tại;
  - bấm thẻ thì mở sơ đồ Đầu vào → Trung gian → Đầu ra của ngành đó, với yếu tố vĩ mô gắn vào từng khâu (kiểu A trong bản phác).
- **Yếu tố quan trọng hơn được tính nặng hơn,** theo tỷ trọng nêu trong báo cáo. Cách quy đổi xem mục "Cách tính".
- **Thêm giá hàng hoá thế giới theo tháng, miễn phí, từ FRED** (chủ sở hữu đồng ý 30/10/2026). Đây là chuỗi IMF Primary Commodity Prices. Kiểm tra ngày 30/10/2026, số liệu đến tháng 9/2026:
  - than Úc `PCOALAUUSDM`; quặng sắt `PIORECRUSDM`; cao su `PRUBBUSDM`; đường `PSUGAISAUSDM`; tôm `PSHRIUSDM`;
  - khí LNG Nhật `PNGASJPUSDM`; nhôm `PALUMUSDM`; đồng `PCOPPUSDM`; lúa mì `PWHEAMTUSDM`; đậu tương `PSOYBUSDM`.

  Giá urê không có trên FRED, nên yếu tố này để xám. Các chuỗi này chỉ dùng cho Chuỗi giá trị, không hiện trong bảng của trang Vĩ mô, giống chuỗi dầu và USD dài hạn của phần Độ nhạy. Chúng được lấy cùng bước `macro-sync`.
- **Giai đoạn sau, không làm trong bản này:** AI của ứng dụng đọc báo cáo ACBS mới để bổ sung hoặc cập nhật chuỗi.

## Mục tiêu

- Có chuỗi cho mọi ngành của 50 mã trong `data\market-symbols.txt` (14 ngành ICB cấp 2, số liệu ngày 30/10/2026):

  | Ngành ICB cấp 2 | Mã |
  |---|---|
  | Ngân hàng | MBB, ACB, BID, CTG, SHB, STB, TCB, VCB, EIB |
  | Bất động sản | KDH, VHM, VIC, KBC, DXG, NLG, IJC |
  | Thực phẩm và đồ uống | MSN, VNM, VHC, KDC, SBT, ANV, PAN |
  | Hóa chất | GVR, DCM, DPM, PHR, DPR |
  | Điện, nước & xăng dầu khí đốt | GAS, REE, NT2, HDG |
  | Hàng & Dịch vụ Công nghiệp | GMD, PVT, VSC, HAH |
  | Dịch vụ tài chính | SSI, HCM, VND |
  | Xây dựng và Vật liệu | BMP, CTD, VCG |
  | Công nghệ Thông tin | FPT, CMG |
  | Bán lẻ | MWG, DGW |
  | Tài nguyên Cơ bản | HPG |
  | Bảo hiểm | BVH |
  | Hàng cá nhân & Gia dụng | PNJ |
  | Dầu khí | PVD |

- **Ngành ICB gộp những mô hình khác nhau thì tách thành chuỗi con.** Mỗi chuỗi con có thẻ riêng. Ví dụ:
  - Hóa chất → cao su tự nhiên (GVR, PHR, DPR) và phân bón (DCM, DPM);
  - Thực phẩm → sữa (VNM), thủy sản (VHC, ANV), đường (SBT), hàng tiêu dùng (MSN, KDC, PAN);
  - Bất động sản → nhà ở (KDH, VHM, VIC, DXG, NLG, IJC) và khu công nghiệp (KBC);
  - Điện, nước & xăng dầu khí đốt → khí (GAS) và điện (REE, NT2, HDG);
  - Hàng & Dịch vụ Công nghiệp → cảng (GMD, VSC), vận tải biển (PVT, HAH);
  - Xây dựng và Vật liệu → nhựa xây dựng (BMP), xây dựng (CTD, VCG).

  Danh sách tách cuối cùng do người soạn quyết, theo nguyên tắc: hai nhóm mã có đầu vào hoặc đầu ra chính khác nhau thì tách. Mỗi mã thuộc đúng một chuỗi.
- Mỗi chuỗi có: Đầu vào, Trung gian, Đầu ra; các yếu tố vĩ mô gắn với khâu chúng tác động; các mã theo dõi thuộc chuỗi.
- Thẻ tổng quan cho biết ngay chuỗi nào đang "thuận gió" và chuỗi nào đang bất lợi.

## Không làm

- Không có khuyến nghị mua bán. Đây là bức tranh mô tả.
- Không dùng AI khi ứng dụng chạy. Phần tốt/xấu được tính bằng quy tắc trên số liệu đã lưu.
- Không thêm nguồn số liệu trả phí.
- Không tự cập nhật nội dung chuỗi từ báo cáo mới (để giai đoạn sau).
- Không gửi Telegram.

## Điều không được xảy ra

- **Không bịa nội dung hay số.** Mỗi mục trong Đầu vào, Trung gian, Đầu ra và mỗi quan hệ "yếu tố → khâu → chiều tác động" phải có ít nhất một nguồn công khai (tên tài liệu, ngày, trang hoặc đường dẫn). Không tìm được nguồn thì không đưa vào, hoặc ghi "chưa có nguồn". Tỷ trọng chỉ ghi khi nguồn có nêu.
- **Không giấu phần chưa đánh giá được.** Yếu tố không có số liệu vẫn có mặt trên sơ đồ và chiếm phần xám trên thanh tốt/xấu.
- **Không hiện chuỗi chưa được duyệt** như thể đã kiểm chứng (xem mục "Duyệt").
- Không trình bày kết quả như lời khuyên đầu tư. Mục có ghi chú: mô tả từ tài liệu công khai và quy tắc đơn giản, có thể sai.

## Ràng buộc

- Chỉ dùng nguồn công khai mà robots.txt cho phép. Không lấy VnExpress. Không đăng nhập thay chủ sở hữu, nên PDF của SSI không dùng được (chỉ có tiêu đề).
- Nguồn đã kiểm tra ngày 30/10/2026:
  - **dùng tốt:** ACBS "Báo cáo Ngành & Doanh nghiệp" (`acbs.com.vn/trung-tam-phan-tich/bao-cao-doanh-nghiep`): PDF công khai, tiếng Việt, trích được chữ;
  - **dùng được:** BSC (`bsc.com.vn/Report/ReportFile/<id>`): PDF công khai, nhưng phần lớn là bản tin ngày hoặc báo cáo tiếng Anh, chữ trích ra có lúc vỡ dấu;
  - **dùng tham khảo:** báo cáo thường niên của doanh nghiệp, số liệu của Tổng cục Thống kê và các hiệp hội ngành (công khai).
- Dữ liệu cá nhân không ra khỏi máy. Thông tin "đang nắm" chỉ dùng để đánh dấu thẻ.
- Theo quy trình chung của repo: TDD, chạy toàn bộ test backend trước mỗi commit, và `verify.ps1` phải đạt trước khi mở PR.

## Nội dung chuỗi

**Lưu ở đâu:** trong repo, dạng tệp cấu hình công khai, ví dụ `config/value-chains.json`. Nội dung là kiến thức công khai, không phải dữ liệu cá nhân, nên được commit và review như code.

**Mỗi chuỗi gồm:**
- mã định danh, tên hiển thị, ngành ICB cấp 2 gốc, danh sách mã thuộc chuỗi;
- ba khâu `input`, `middle`, `output`; mỗi khâu là danh sách mục (tên, mô tả ngắn, tỷ trọng nếu nguồn có nêu, nguồn);
- danh sách yếu tố vĩ mô (xem dưới);
- ngày soạn và phiên bản nội dung.

**Mỗi yếu tố vĩ mô gồm:**
- khâu bị tác động (`input`, `middle` hoặc `output`) và mục cụ thể nếu có;
- chỉ số đã lưu tương ứng, lấy trong 17 chỉ số của `config/macro-indicators.json`; hoặc `null` nếu ứng dụng chưa có chuỗi số liệu (ví dụ giá than, quặng sắt, giá thép, giá urê, giá cao su);
- chiều tác động: chỉ số **tăng** thì tốt hay xấu cho ngành;
- mức quan trọng **chính / phụ / nhỏ**, lý do chọn mức, và tỷ trọng gốc nếu nguồn có nêu;
- nguồn.

**Soạn nội dung (một lần, khi làm tính năng):**
- Người làm đọc báo cáo công khai và ghi lại từng mục kèm nguồn.
- Ưu tiên báo cáo ACBS ngành và doanh nghiệp của chính các mã trong chuỗi, sau đó đến báo cáo thường niên của các mã đó.
- Mỗi chuỗi kèm một danh sách nguồn đã dùng để chủ sở hữu tự mở kiểm tra.

## Cách tính tốt/xấu

1. **Chỉ số có quy tắc riêng thì dùng lại quy tắc đang có trong `macro-indicators.json`** (người làm quyết, 30/10/2026):
   - PMI đọc "lên" khi ≥ 50 và không giảm, "xuống" khi < 50 và không tăng, còn lại là "đi ngang";
   - khối ngoại đọc theo dấu của tổng ròng 20 phiên;
   - lượng nước về các hồ thủy điện lớn (EVN) đọc theo mức so cùng ngày năm trước, bình quân 7 ngày, ngưỡng ±10 điểm: nước về theo mùa nên so với một tháng trước sẽ đọc mùa khô thành "xấu" (chủ sở hữu duyệt, 20/11/2026). Số liệu quá 7 ngày là cũ;
   - sản lượng container qua cảng (VPA) đọc theo mức so cùng kỳ của tháng mới nhất, ngưỡng ±2 điểm (chủ sở hữu duyệt, 20/11/2026);
   - cước container SCFI (theo tuần, quá 14 ngày là cũ), cước tàu dầu CTFI (theo ngày, quá 7 ngày là cũ) của Sở Giao dịch Vận tải biển Thượng Hải và giá thép cuộn cán nóng trên sàn SHFE (quá 10 ngày là cũ) đọc theo mục 2; khi chuỗi chưa đủ một tháng thì so với điểm sớm nhất và ghi rõ từ ngày nào. Từ 23/11/2026 (chủ sở hữu duyệt), chuỗi SHFE có
     thêm phiên giao dịch cuối của mỗi quý trong 12 quý gần nhất. Gặp ngày nghỉ thì lùi từng ngày, tối đa 10 ngày; các lần gọi cách nhau 2 giây.
     Mỗi quý chỉ thử một lần, dù có tìm được số hay không (`data/macro-state/shfe-hrc-quarters.json`). Phần này phục vụ cờ "Giá bán giảm, dự
     phòng không tăng";
   - nhu cầu CNTT ở thị trường chính dùng số đại diện là đầu tư phần mềm của doanh nghiệp Mỹ theo quý (FRED/BEA), so quý trước, ngưỡng ±1%, quá 220 ngày là cũ (quý ghi ngày đầu quý, ra sau khoảng 4 tháng và là số mới nhất tới khoảng 7 tháng); trang ghi rõ là số đại diện (chủ sở hữu duyệt, 20/11/2026).
   Các chỉ số khác đọc theo mục 2.
2. **Chiều đi của chỉ số:** dùng lại cách của "Chuỗi tác động vĩ mô" (`domain/macro_chain.py`): so điểm mới nhất với điểm cách khoảng một tháng; trong một ngưỡng nhỏ thì coi là "đi ngang". Mỗi chỉ số cần ngưỡng riêng (biến động theo tỷ lệ cho giá, theo điểm phần trăm cho lãi suất và CPI). Chọn ngưỡng cụ thể cho từng chỉ số là việc của người làm, ghi rõ trong code, hiện được trên trang.
3. **Kết quả của từng yếu tố** là một trong bốn:
   - **tốt:** chỉ số đi theo chiều có lợi;
   - **xấu:** chỉ số đi theo chiều bất lợi;
   - **trung tính:** chỉ số đi ngang;
   - **chưa đánh giá được:** không có chỉ số, chưa có số liệu, hoặc số liệu quá cũ (dùng ngưỡng "cũ" sẵn có của từng chỉ số).
4. **Trọng số:**
   - **chính = 3, phụ = 2, nhỏ = 1**;
   - nguồn nêu tỷ trọng thì quy về mức như sau, tính trên điểm giữa nếu tỷ trọng là một khoảng: **≥ 25% là chính, 10–25% là phụ, < 10% là nhỏ**. Tỷ trọng gốc vẫn hiện bên cạnh;
   - nguồn không nêu số (thường gặp ở phía đầu ra) thì người soạn gán mức kèm lý do, và chủ sở hữu duyệt mức này cùng chuỗi.
   - Vì đầu vào và đầu ra không cùng thang đo, cả hai đều được quy về ba mức trước khi cộng.
5. **Thanh tốt/xấu của thẻ:** phần trăm trọng số của tốt, xấu, trung tính và chưa đánh giá được. Ví dụ: "tốt 55% · xấu 15% · trung tính 0% · chưa đánh giá được 30%".
6. **Nhãn tổng của thẻ** (mỗi thẻ một nhãn):
   - **Thuận gió:** tốt − xấu ≥ 20 điểm phần trăm;
   - **Ngược gió:** xấu − tốt ≥ 20 điểm phần trăm;
   - **Trung tính:** các trường hợp còn lại;
   - **Chưa đủ dữ liệu:** phần chưa đánh giá được > 50%. Nhãn này ưu tiên hơn ba nhãn trên.

## Giao diện

**Vị trí:** ban đầu là mục mới "Chuỗi giá trị" trong trang Thị trường & Ngành, đặt dưới mục "Diễn biến theo ngành".

Từ 15/11/2026, theo đề xuất của chủ sở hữu, Chuỗi giá trị chuyển sang trang **Phân tích ngành** (`/sectors`, trước đây tên là "Ngành theo quý"). Trang này có hai phần con, mở dạng tab: "Ngành theo quý" và "Chuỗi giá trị" (`/sectors?tab=chuoi-gia-tri`).

Cũng trong ngày 15/11/2026, chủ sở hữu chốt lại: **Phân tích ngành** là một nhóm menu riêng, ngang hàng với "Vĩ mô & thị trường", gồm hai trang:
- **Chuỗi giá trị** (`/value-chains`);
- **Ngành theo quý** (`/sectors`), gồm Bản đồ nhiệt theo quý và Định giá ngành.

Địa chỉ cũ `/sectors?tab=chuoi-gia-tri` tự chuyển sang `/value-chains`.

**Thẻ tổng quan:**
- Mỗi chuỗi một thẻ, gồm tên, thanh tốt/xấu, nhãn tổng và số mã theo dõi.
- Thẻ có mã đang nắm thì hiện dấu "Đang nắm".
- Thứ tự thẻ: Thuận gió → Trung tính → Ngược gió → Chưa đủ dữ liệu; trong cùng nhãn, xếp theo (tốt − xấu) giảm dần.

**Bấm thẻ** thì mở sơ đồ ngay bên dưới, mỗi lúc chỉ mở một thẻ:
- ba cột Đầu vào → Trung gian → Đầu ra; trên màn hình hẹp, ba cột xếp dọc;
- mỗi mục có nguồn nhỏ bên dưới, bấm vào để mở tài liệu;
- mỗi yếu tố vĩ mô là một nhãn màu (xanh tốt, đỏ xấu, xám trung tính hoặc chưa đánh giá được), gắn vào đúng khâu. Nhãn ghi: tên chỉ số, chiều đi và mức thay đổi một tháng, mức quan trọng, và ngày của số liệu mới nhất;
- danh sách mã theo dõi trong chuỗi, mỗi mã là link tới Hồ sơ doanh nghiệp (`/research/<mã>`).

**Yêu cầu chung:**
- Không cuộn ngang ở màn hình rộng 375px.
- Màu không phải cách duy nhất để phân biệt tốt và xấu: nhãn có thêm chữ "tốt / xấu / …".

## Duyệt

- Tệp chuỗi có trạng thái cho từng chuỗi: **nháp** hoặc **đã duyệt**.
- Chủ sở hữu duyệt bằng cách xem nội dung, nguồn và mức quan trọng. Người làm chọn cách cụ thể, theo một trong hai hướng:
  - duyệt trong ứng dụng, giống luồng duyệt danh sách nghiên cứu, gắn với phiên bản nội dung; sửa nội dung thì phải duyệt lại;
  - duyệt qua review PR.
- Chuỗi nháp vẫn hiện trên trang, nhưng có nhãn "Chưa duyệt" và không có nhãn tổng.
- **Đã chọn (chủ sở hữu đồng ý 15/11/2026): duyệt trong ứng dụng.**
  - Mỗi sơ đồ có nút "Duyệt chuỗi này", kèm ô ghi chú không bắt buộc, và nút "Bỏ duyệt".
  - Lần duyệt lưu trong `data/value-chain-approvals.json`, kèm dấu vân tay của nội dung chuỗi. Dấu vân tay tính trên các khâu, các yếu tố, các mã và các nguồn chuỗi đó trích dẫn; trạng thái không nằm trong đó.
  - Nội dung đổi thì chuỗi tự về "Chưa duyệt", và trang báo lần duyệt cũ là của nội dung khác.
  - `"status": "approved"` trong tệp cấu hình vẫn được tính là đã duyệt.
- Cũng từ 15/11/2026, các yếu tố sau đọc theo chuỗi số liệu:
  - "Dòng vốn FDI" theo vốn FDI giải ngân so với cùng kỳ;
  - "Giá khí đầu vào" của nhiệt điện khí theo giá LNG Nhật Bản (chỉ là thước đo gần đúng);
  - "Giải ngân đầu tư công" theo vốn đầu tư từ ngân sách lũy kế so với cùng kỳ;
  - "Sức mua người tiêu dùng" theo tổng mức bán lẻ tháng so với cùng kỳ.

  Hai chuỗi cuối lấy từ báo cáo tháng của Cục Thống kê. Các chỉ số tăng trưởng đọc theo điểm phần trăm; thay đổi trong vòng 1 điểm được coi là đi ngang.
- **Thêm nguồn (chủ sở hữu đồng ý ngày 15/11/2026):**
  - **"Giá urê"** đọc theo giá urê thế giới (Trung Đông, f.o.b.), lấy từ bảng giá hàng hóa hằng tháng của World Bank. Tệp xlsx được tìm qua trang commodity-markets, và chỉ tải lại khi còn thiếu giá của tháng trước.
  - **"Sản lượng container qua cảng"** đọc theo sản lượng container so với cùng kỳ, lấy từ bài thống kê hằng tháng của Hiệp hội Cảng biển Việt Nam. Bài đầu tiên là tháng 10/2026, nên chuỗi số dày dần theo từng tháng.
  - Cả hai nguồn đều đã được kiểm tra robots.txt.
  - **"Xuất khẩu cá tra"** là yếu tố mới, mức chính, thêm vào chuỗi Thủy sản (VHC, ANV) theo yêu cầu của chủ sở hữu ngày 15/11/2026. Yếu tố này thay cho giá tôm thế giới, vì không có nguồn nối giá tôm với hai doanh nghiệp cá tra.
    - Số liệu là kim ngạch xuất khẩu cá tra trong tháng so với cùng kỳ, đọc từ bài tổng kết hằng tháng công khai của VASEP.
    - Trang thống kê của VASEP bắt đăng nhập nên không dùng.
    - robots.txt của VASEP chặn các đường dẫn chứa một số chuỗi ký tự; bài nào có đường dẫn như vậy thì bỏ qua.
- **Yếu tố sự kiện (cùng ngày, sửa quy tắc ở mục "Cách tính", chủ sở hữu đồng ý):**
  - Thuế quan và phòng vệ thương mại nay có `"kind": "event"`, không gắn chuỗi số liệu nào.
  - Các yếu tố này vẫn hiện trên sơ đồ, kèm link tới Lịch và nhật ký vĩ mô, nhưng không tính vào thanh tốt/xấu.
  - Chuỗi chỉ có yếu tố sự kiện thì thẻ ghi "chưa có yếu tố đo được"; khi đã duyệt, nhãn tổng là "Chưa đủ dữ liệu".

## Kiểm thử

- Quy tắc tốt/xấu, trọng số và nhãn tổng: test đơn vị với số liệu tổng hợp, gồm cả trường hợp thiếu số liệu, số liệu cũ, chỉ số đi ngang, và tỷ trọng ở ranh giới 10% và 25%.
- Tệp chuỗi: test kiểm tra cấu trúc. Mỗi mục và mỗi yếu tố đều có nguồn; mỗi chỉ số được nhắc tới có thật trong `macro-indicators.json`; mỗi mã thuộc đúng một chuỗi; mỗi mã trong danh sách theo dõi có chuỗi.

**Bổ sung 21/12/2026 (chủ sở hữu duyệt): mã tham khảo.** Ngành bài học nêu mà chưa có mã nào trong danh sách theo dõi (Viễn thông, Y tế) vẫn có chuỗi, soạn từ báo cáo công khai của một mã tiêu biểu ngoài danh sách. Chuỗi đó mang `reference: true`; trang ghi "Mã tham khảo (chưa theo dõi): <mã>" thay cho "Mã theo dõi", thẻ chuỗi ghi "Mã tham khảo:". Quy tắc mỗi mã theo dõi thuộc đúng một chuỗi giữ nguyên; kiểm tra "mỗi mã theo dõi có chuỗi" bỏ qua chuỗi tham khảo. Cờ chỉ vào dấu duyệt khi bằng true, nên các chuỗi đã duyệt trước đó không phải duyệt lại.

**Bổ sung 21/12/2026 (chủ sở hữu chọn): nhập khẩu dược theo Hải quan.** Chuỗi Dược phẩm có hai yếu tố số từ bảng "Nhập khẩu hàng hóa theo tháng" (sơ bộ) của Cục Hải quan: trị giá nhập khẩu nguyên phụ liệu dược phẩm (khâu Trung gian, phụ, tăng là tốt: tín hiệu sản lượng thuốc sản xuất trong nước; giá đầu vào đã có yếu tố giá dầu Brent) và dược phẩm thành phẩm (khâu Đầu ra, phụ, tăng là xấu: thuốc nhập cạnh tranh). Phép so: tổng 3 tháng gần nhất so với cùng 3 tháng năm trước, ngưỡng ±5%; thiếu bất kỳ tháng nào trong sáu tháng thì ghi "chưa có số cùng kỳ năm trước". Lượt 20:00 lấy danh sách bản công bố qua API thống kê của trang Hải quan (khoảng 1 năm rưỡi), đọc mỗi tháng một lần từ tệp PDF trên files.customs.gov.vn (`market/customs_imports.py`), kiểm số trong tháng không vượt lũy kế bên cạnh; số sơ bộ không được đọc lại khi có số chính thức (tệp chính thức nằm trong mạng nội bộ Hải quan).

**Bổ sung 21/12/2026 (chủ sở hữu chọn): thêm số Hải quan cho các chuỗi khác.** Cùng cách đọc và phép so (tổng 3 tháng so cùng 3 tháng năm trước, ±5%), trọng số phụ, kèm bảng "Xuất khẩu hàng hóa theo tháng": Dệt may — trị giá xuất khẩu hàng dệt may (Đầu ra, tăng tốt); Thép — lượng xuất khẩu sắt thép (Đầu ra, tăng tốt) và lượng nhập khẩu sắt thép (Đầu ra, tăng xấu: cạnh tranh trong nước); Tôn mạ — lượng xuất khẩu sắt thép (mọi loại, không riêng tôn mạ); Cao su và Phân bón — lượng xuất khẩu (Đầu ra, tăng tốt; mặt hàng tính theo tấn so sản lượng vì giá đã có yếu tố khác). Ống nhựa: yếu tố "Giá PVC" (Đầu vào, chính, tăng xấu) lấy giá nhập khẩu bình quân mọi loại chất dẻo nguyên liệu (trị giá ÷ lượng mỗi tháng, USD/tấn), là số đại diện, không riêng PVC; phép so dùng bình quân giá ba tháng. Thép (chủ sở hữu chọn cùng ngày): yếu tố "Giá than luyện thép" lấy giá nhập khẩu bình quân mọi loại than (phần lớn là than nhiệt điện), đổi tên "Giá than nhập khẩu (bình quân mọi loại, Hải quan)", hạ xuống trọng số phụ và bỏ tỷ trọng 40% (con số giữ trong lý do) vì số đại diện yếu. Nhập khẩu sữa không thêm vào chuỗi Sữa: hướng tác động không rõ, giá đầu vào đã có số FAO.

**Bổ sung 21/12/2026 (chủ sở hữu yêu cầu): bảng số Hải quan trên Vĩ mô.** Khối "Xuất nhập khẩu theo tháng (Hải quan)" (sau Sự kiện vĩ mô → ngành, route `/internal/macro/customs`) liệt kê mọi chuỗi số Hải quan: 6 tháng gần nhất có trong kho (trị giá theo triệu USD, lượng theo nghìn tấn, giá bình quân USD/tấn), phép so 3 tháng với cùng kỳ năm trước như Chuỗi giá trị dùng, chuỗi nào đọc số đó và link bảng gần nhất. Tháng chưa có trong kho để trống, không ghi 0; chuỗi số chưa có thì ghi "chưa có số trong kho", thiếu tháng cùng kỳ thì ghi "chưa có số cùng kỳ năm trước". Khối chỉ có số, không có nhãn tốt/xấu, nên không vào Bảng tóm tắt vĩ mô.
- API và giao diện: test route và test e2e trên dữ liệu tổng hợp, gồm thứ tự thẻ, mở sơ đồ, link tới Hồ sơ doanh nghiệp, và không cuộn ngang ở 375px.

## Để người làm quyết

- Ngưỡng "đi ngang" cụ thể của từng chỉ số.
- Danh sách chuỗi con cuối cùng, theo nguyên tắc ở mục "Mục tiêu".
- Danh sách theo dõi và tệp chuỗi lệch nhau (người làm quyết, 30/10/2026):
  - khi chạy, mã đang theo dõi mà chưa có chuỗi hiện thành thông báo "chưa có chuỗi giá trị" trên trang;
  - test kiểm tra độ phủ dựa trên bản sao danh sách 50 mã trong spec này, vì `data\` không có trong Git.
- Cấu trúc chính xác của tệp cấu hình và của API.
- Cách duyệt cụ thể, trong hai hướng ở mục "Duyệt".
- Bố cục chi tiết, miễn là theo kiểu C và các yêu cầu ở mục "Giao diện".

## Bỏ ngành Thủy sản (21/11/2026)
Chủ sở hữu bỏ ngành Thủy sản và hai mã VHC, ANV khỏi phần mềm: không còn chuỗi Thủy sản; ứng dụng ngừng đọc xuất khẩu cá tra (VASEP) và
giá tôm thế giới (FRED), giá tôm cũng không còn là lựa chọn của Bảng đèn chỉ báo sớm. Danh sách theo dõi còn 48 mã. Sổ riêng (giao dịch,
luận điểm, nhật ký, cảnh báo) giữ nguyên.

**Bổ sung 21/12/2026 (chủ sở hữu yêu cầu): công cụ MCP `xuat_nhap_khau`.** Claude đọc cùng bảng số Hải quan theo tháng của Vĩ mô (mặc định 6 tháng, tối đa 24): số từng tháng, phép so 3 tháng với cùng kỳ năm trước, chuỗi giá trị đọc dòng đó (tên chuỗi qua bộ che mã như các công cụ khác) và link bảng gần nhất. Kho chưa có chuỗi số nào thì trả thiếu kèm lý do.

**Bổ sung 21/12/2026 (chủ sở hữu chọn): nhắc khi Hải quan không đọc được.** Lỗi số Hải quan đi qua Nhắc lỗi nguồn như mọi nguồn khác (3 lượt liên tiếp thì nhắc một lần qua Telegram, nhắc lại khi lấy được; Cài đặt liệt kê), kèm lý do bằng chữ: danh sách bản công bố không đọc được, tệp bảng tháng không đọc được, tệp không đúng tháng, bảng không còn dòng mặt hàng, số trong tháng lớn hơn lũy kế (đọc lệch cột), hay quá 75 ngày chưa có bảng tháng mới. Một dòng thiếu hay đọc lệch chỉ làm lỗi mặt hàng đó; các dòng khác của bảng vẫn lưu, và bảng được đọc lại ở lượt sau. Mặt hàng có tháng mới nhất cũ hơn 75 ngày (ngưỡng "cũ" của bảng Vĩ mô, tức lỡ hai kỳ công bố) báo lỗi cả khi mọi bảng trong danh sách đã đọc, để Hải quan ngừng đăng không bị im lặng. Cài đặt nêu mọi lý do khác nhau của một nguồn.

**Bổ sung 21/12/2026 (chủ sở hữu yêu cầu): số chính thức của Hải quan thay số sơ bộ.** Mỗi bảng tháng ra ba đợt trên cùng danh sách của API thống kê: sơ bộ đầu tháng sau, điều chỉnh vài tháng sau (bảng tháng 01–06/2026 ra ngày 23/09/2026), chính thức khoảng một năm rưỡi sau (bảng tháng 07–12/2025 ra ngày 24/04/2026); bản chưa ra trỏ vào mạng nội bộ Hải quan kèm ngày dự kiến. Mỗi tháng lấy bản tốt nhất đã có trên files.customs.gov.vn (chính thức, rồi điều chỉnh, rồi sơ bộ); tháng trong kho đang giữ bản kém hơn được đọc lại một lần, số ghi đè theo ngày, giữ ngày thấy lần đầu, và mỗi số ghi bản (`ban`). Bảng Vĩ mô ghi bản dưới mỗi tháng (các mặt hàng khác bản thì "nhiều bản"), công cụ `xuat_nhap_khau` trả `ban_thang`. Phép so 3 tháng có thể so số sơ bộ năm nay với số chính thức năm trước; lưu ý của bảng nói rõ. Đối chiếu 21/12/2026: chính thức và điều chỉnh lệch sơ bộ dưới 1% ở hầu hết mặt hàng, riêng lượng nhập khẩu sắt thép tháng 6/2026 bản điều chỉnh thấp hơn sơ bộ 6,8%.

**Bổ sung 21/12/2026 (chủ sở hữu chọn): giá thép đại diện giá vật liệu xây dựng.** Không có chỉ số giá vật liệu xây dựng toàn quốc công bố hằng tháng: Bộ Xây dựng công bố chỉ số giá xây dựng quốc gia theo năm (năm 2026: Quyết định 2121/QĐ-BXD ngày 11/12/2026), các tỉnh công bố riêng theo tháng hoặc quý, Cục Thống kê chỉ có chỉ số giá nguyên nhiên vật liệu dùng cho sản xuất theo quý, gộp mọi ngành. Chuỗi Xây dựng hạ tầng: yếu tố vật liệu đổi tên "Giá thép (HRC, đại diện giá vật liệu xây dựng)", đọc giá thép cuộn cán nóng mà chuỗi Thép dùng (`com_steel_hrc`), hạ xuống trọng số phụ. Chuỗi Hạ tầng viễn thông và xây lắp giữ "Giá vật liệu xây dựng và thiết bị" chưa có chuỗi số, vì thiết bị và tấm pin không theo giá thép.

**Bổ sung 02/01/2027 (chủ sở hữu yêu cầu): rút gọn trên điện thoại.** Màn hình từ 650px trở xuống, mỗi chuỗi chiếm một dòng ở cả ba khối, bấm vào mới hiện phần còn lại: Hiệu suất theo kỳ hiện mức 1 tháng, Định giá chuỗi so với 5 năm hiện Vị trí P/E, Chuỗi giá trị hiện nhãn và thanh tốt/xấu. Thẻ đang gập vẫn ghi "thiếu N số" khi có yếu tố chưa đánh giá được; lý do hiện khi mở. Màn hình rộng giữ nguyên.
