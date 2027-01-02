# Văn bản công bố cho Claude (MCP)

Bản nháp ngày 28/11/2026, chờ chủ sở hữu duyệt. Chủ sở hữu đã chọn phương án A và chỉ làm cho các mã đang theo dõi.

## Mục đích

Claude cần tự trả lời được ba loại câu hỏi về một mã đang theo dõi, từ văn bản công bố của chính công ty:

1. Khoản lãi bất thường đến từ đâu (thuyết minh doanh thu tài chính, thu nhập khác, các sự kiện quan trọng trong kỳ).
2. Công ty vay ai, bao nhiêu, kỳ hạn, tài sản đảm bảo (thuyết minh vay).
3. HĐQT hoặc Tổng Giám đốc vừa quyết định gì (nghị quyết, quyết định, công bố thông tin bất thường).

Hôm 28/11/2026 các câu hỏi này với KDH phải tải tay và đọc OCR từng tệp. Mục tiêu là lượt chạy tối tự làm việc đó và Claude chỉ việc tìm trong chữ đã lưu.

## Không làm

- Không tóm tắt hay diễn giải bằng AI ở bước lưu; chỉ lưu chữ đọc được, theo trang.
- Không làm cho mã ngoài danh sách theo dõi; không tìm văn bản của cả sàn.
- MCP không tải, không OCR, không ghi gì (giữ đúng spec MCP 26/11: chỉ đọc tệp trong `data/`).
- Không đoán số khi OCR mờ: trả nguyên đoạn chữ kèm số trang để kiểm lại.

## Ràng buộc

- Danh sách mã theo dõi là dữ liệu riêng: tệp nguồn của từng mã nằm ở `data/report-sources.json` (không vào Git); MCP không liệt kê mã nào có văn bản, và với mã không có văn bản chỉ trả "chưa có văn bản công bố của <mã> trong kho", không nói vì sao.
- Nguồn đọc theo robots.txt; không lấy VnExpress. User-Agent như các bước khác (`investment-agent/0.1 (personal use)`).
- OCR chạy trên máy (Tesseract, tiếng Việt, `insights/ocr.py`); không gửi tệp hay chữ cho dịch vụ ngoài.
- Lượt 20:00 đã có nhiều bước; bước mới có giới hạn thời gian và số tệp mỗi đêm.

## Nguồn

| Loại văn bản | Nguồn | Cách chọn tệp |
|---|---|---|
| Báo cáo tài chính (quý, soát xét 6 tháng, kiểm toán năm) | Trang cổ đông của công ty, đường dẫn ghi trong `data/report-sources.json` | Liên kết `.pdf` trên trang có nhãn chứa "BCTC" hoặc "Báo cáo tài chính"; ưu tiên bản hợp nhất; bỏ bản công ty mẹ khi cùng kỳ có bản hợp nhất |
| Nghị quyết, quyết định, công bố bất thường | (1) Trang công bố thông tin của công ty nếu có trong tệp nguồn; (2) luồng tin VNDirect theo mã (`v4/news?q=tagCodes:<MÃ>`, tệp đính kèm) | Nhãn hoặc tiêu đề chứa "Nghị quyết", "NQ HĐQT", "Quyết định", "ĐHĐCĐ"; loại tin VNDirect `resolutions`, `meeting`, `other_rights`, `management_reports` |

- Hôm 28/11 quyết định chuyển nhượng vốn Bình Trưng Mới (05/06/2026) chỉ có trên trang của KDH, không có trên VNDirect, nên trang công bố thông tin của công ty là nguồn chính cho nghị quyết khi có.
- Cùng một văn bản từ hai nguồn (cùng ngày, tiêu đề gần giống) chỉ lưu một lần.
- `data/report-sources.json`: `{"<MÃ>": {"bctc": "<url>", "cbtt": "<url>" | null, "kiem_tra": "YYYY-MM-DD", "robots": "allow"}}`. Mã không có trong tệp chỉ dùng nguồn VNDirect. Lệnh CLI kiểm robots.txt và báo liên kết đọc được trước khi thêm một mã.
- Phạm vi lần tải đầu: văn bản từ 01/04/2026 (báo cáo quý II/2026 trở đi); sau đó chỉ văn bản mới.

## Lượt chạy

- Bước `filings-sync` trong lượt 20:00, sau `insider-docs-sync`, `jobs.step --timeout 2700` (1800 trước 02/01/2027).
- Mỗi đêm: đọc trang nguồn của từng mã theo dõi (một lần gọi mỗi trang, nghỉ 1 giây), lập danh sách tệp mới, rồi tải và OCR tối đa 60 tệp từ 20/12/2026, thứ tự đọc mới ở "Bổ sung 20/12/2026 (5)" (trước đó 20 tệp, chủ sở hữu nâng từ 4 ngày 28/11/2026, sau khi lượt chạy thử để 901 văn bản chờ), xoay vòng theo mã (chủ sở hữu, 14/12/2026): mỗi vòng mỗi mã được một tệp theo thứ tự của chính mã đó (báo cáo tài chính trước nghị quyết, mới nhất trước), vòng sau mới tới tệp thứ hai; trong một vòng cũng xếp theo thứ tự ấy. Trước đó cả hàng đợi xếp chung (báo cáo tài chính trước, rồi nghị quyết mới nhất trước), nên một mã có 85 báo cáo chờ chiếm hết lượt nhiều đêm trong khi 921 nghị quyết của 55 mã chờ. Hết 25 phút thì dừng và để phần còn lại cho đêm sau.
- Thời gian tính từ đầu bước (cả lúc đọc trang nguồn); một tệp chỉ bắt đầu khi còn ít nhất 10 phút, OCR mỗi tệp tối đa 8 phút. Mỗi lần bắt đầu một tệp được tính là một lần thử trước khi tải, nên tệp làm bước bị dừng giữa chừng không bị thử mãi.
- Trang OCR không đọc được ghi vào `trang_chua_doc` và hiện trong danh sách của công cụ; không giấu.
- robots.txt được kiểm mỗi đêm cho trang công ty và tệp PDF trên trang đó; không có robots.txt (404, 410) thì được đọc, lỗi khác thì không đọc đêm đó.
- Bỏ trùng (sửa sau rà soát 28/11): đường dẫn khác nhau là văn bản khác nhau; tệp VNDirect chỉ bỏ khi trùng tên tệp với tệp của công ty; báo cáo riêng (Công ty Mẹ) chỉ bỏ khi cùng ngày có bản hợp nhất.
- Tệp quá 30 MB hoặc quá 120 trang: lưu tên, đường dẫn, lý do bỏ qua; không tải lại.
- Lỗi một tệp không dừng các tệp khác; tệp lỗi được thử lại tối đa 3 đêm.
- Lưu `data/filings/<MÃ>/<id>.json`: `ma`, `loai` (`bctc` | `nghi_quyet`), `tieu_de`, `ngay` (ngày trong nhãn hoặc tin; thiếu thì `null`), `nguon` (url), `trang_nguon`, `lay_luc`, `so_trang`, `ocr` (số trang đọc bằng OCR), `trang` (danh sách chữ theo trang). Không giữ tệp PDF.
- Mỗi bước ghi một dòng vào `logs/scheduler.log` như các bước khác.

## Công cụ MCP

`van_ban_cong_bo(ma, tu_khoa=None, loai=None, tu_ngay=None)` trong `public_tools.py`, đăng ký ở `mcp_server`.

- Không có `tu_khoa`: danh sách văn bản đã lưu của mã (`tieu_de`, `loai`, `ngay`, `so_trang`, `ocr`, `nguon`), mới nhất trước, tối đa 40.
- Có `tu_khoa`: các đoạn khớp (không phân biệt dấu và hoa thường), mỗi đoạn khoảng 600 ký tự quanh chỗ khớp, kèm `tieu_de`, `ngay`, `trang`, `nguon`; tối đa 12 đoạn, văn bản mới trước. Vượt thì ghi `con_nua: true`.
- `loai` lọc `bctc` hoặc `nghi_quyet`; `tu_ngay` lọc theo ngày văn bản.
- Luôn kèm `luu_y`: chữ đọc từ bản scan bằng OCR có thể sai số, ngày, dấu; con số quan trọng thì kiểm ở trang ghi kèm.
- Thiếu: `thieu: true`, lý do "chưa có văn bản công bố của <mã> trong kho" (cùng câu cho mọi trường hợp không có).
- Kèm: hướng dẫn dùng trong `docs/claude-project-instructions.md`, skill `/dautu-ma` (gợi ý tìm "thoái vốn", "thu nhập khác", "vay" khi lợi nhuận có cảnh báo ngoài bán hàng), danh sách công cụ đã duyệt trong test, plugin 0.30.0.

## Bổ sung 28/11/2026: báo cáo tài chính từ CafeF (chủ sở hữu duyệt 28/11/2026)

Dò trang cổ đông của 56 mã theo dõi chỉ tìm được trang báo cáo tài chính cho 10 mã: phần lớn website doanh nghiệp lớn nạp danh sách tài liệu bằng JavaScript (mã trang chỉ có khuôn `{{item.title}}`, `${fileUrl}`), một số chặn truy cập tự động hoặc robots.txt không cho đọc. CafeF có danh mục báo cáo tài chính cho mọi mã HOSE: `https://cafef.vn/du-lieu/Ajax/PageNew/FileBCTC.ashx?Symbol=<MÃ>&Type=1&Year=0` trả JSON (`Quarter`, `Year`, `Time` như "Q3/2026", `Name` như "Báo cáo tài chính hợp nhất quý 3 năm 2026", `Link` tới PDF trên `cafefnew.mediacdn.vn`). robots.txt của cafef.vn là `Allow: /`; mediacdn không có robots.txt (404). Kiểm 28/11/2026 với KDH (196 báo cáo) và MBB (188).

- Báo cáo tài chính lấy từ CafeF cho mọi mã theo dõi; trang báo cáo tài chính của công ty chỉ dùng khi CafeF không có báo cáo nào của mã đó. Trang công bố thông tin của công ty và VNDirect vẫn là nguồn nghị quyết như trên.
- Cùng `Time` có bản hợp nhất thì bỏ bản công ty mẹ; không có thì giữ bản công ty mẹ.
- Ngày văn bản: 8 chữ số `YYYYMMDD` ngay sau `<MÃ>_` trong tên tệp; không đọc được thì `null`. Vẫn chỉ lấy văn bản từ 01/04/2026. Một số tệp cũ không có ngày trong tên (ví dụ quý I/2026 của KDH, MBB): giữ khi `Year` của CafeF từ năm 2026, để báo cáo các năm trước không lọt qua bộ lọc ngày (quyết định của người làm).
- Một lần gọi CafeF mỗi mã mỗi đêm, nghỉ 1 giây; CafeF lỗi thì ghi `page_errors` và dùng trang công ty nếu có.
- `nguon` là đường dẫn PDF trên mediacdn (bỏ `?v=…`), `trang_nguon` là đường dẫn danh mục CafeF của mã (`FileBCTC.ashx?Symbol=<MÃ>…`; trang mã trên CafeF có tên công ty trong đường dẫn nên không dựng được từ mã, quyết định của người làm).
- Khối lượng lần đầu: khoảng 3–4 báo cáo hợp nhất mỗi mã từ 04/2026 (quý I, bán niên soát xét, quý III), tức khoảng 200 tệp. Lượt chạy thử đọc một báo cáo 40–110 trang trong khoảng 5–6 phút, nên với 25 phút mỗi đêm mất khoảng 7 tuần; mỗi quý sau thêm khoảng 56 báo cáo.

## Các cách đã cân nhắc

| | Cách | Lý do chọn hay không |
|---|---|---|
| **A (chọn)** | Trang cổ đông công ty cho báo cáo tài chính, nghị quyết từ trang công ty và VNDirect; OCR mỗi đêm; MCP tìm trong chữ đã lưu | Trả lời được cả ba loại câu hỏi |
| B | Chỉ luồng tin VNDirect | Không có báo cáo tài chính, không trả lời được hai câu hỏi chính |
| C | Như A nhưng chạy tay | Claude không tự có dữ liệu |
| (loại) | API tin HOSE | `newstype/-1` chỉ có tin của HOSE; không tìm thấy luồng tin doanh nghiệp lọc theo mã (kiểm 28/11/2026) |
| (loại) | MCP tự tải và OCR khi được hỏi | Trái spec MCP (không gọi nguồn ngoài, không ghi); OCR 50–60 trang mất vài phút |

## Các quyết định của người thiết kế (chủ sở hữu kiểm khi đọc)

- 60 tệp và 25 phút mỗi đêm (ban đầu 4, rồi 20 tệp tới 20/12/2026). Một báo cáo tài chính 40–110 trang chiếm gần hết một suất 10 phút; một nghị quyết 2–3 trang chỉ khoảng một phút, nên đêm có nghị quyết đọc được nhiều tệp hơn.
- Chỉ lưu chữ, không giữ PDF (một báo cáo 8–11 MB, chữ khoảng 100–200 KB).
- Đoạn trích 600 ký tự, tối đa 12 đoạn mỗi lần hỏi, để câu trả lời của công cụ vừa phải.
- Danh sách nguồn 56 mã do Claude tìm và kiểm robots.txt, chủ sở hữu duyệt trước khi bật bước chạy tối.

## Để người làm tự quyết

- Cách nhận diện ngày trong nhãn liên kết (ví dụ "(29/07/2026)") và trong đường dẫn.
- Ngưỡng "tiêu đề gần giống" khi bỏ trùng.
- Cách chia nhỏ mã nguồn giữa các tệp `market/…`, miễn `public_tools.py` chỉ import `investment_agent.market…`.

## Bổ sung 28/11/2026 (2): xem tiếp các đoạn khớp (chủ sở hữu duyệt 28/11/2026)

Thử với một báo cáo hợp nhất quý III đọc từ CafeF: từ khóa "vay" khớp ở bảng cân đối, lưu chuyển tiền tệ và phần chính sách kế toán, nên 12 đoạn đầu (theo thứ tự trang) chưa tới thuyết minh vay chi tiết ở trang sau; `con_nua` là true nhưng không có cách lấy tiếp.

- `van_ban_cong_bo` thêm tham số `bo_qua` (số nguyên ≥ 0, mặc định 0): bỏ qua chừng ấy đoạn khớp đầu rồi trả tối đa 12 đoạn tiếp theo, cùng thứ tự như nay (văn bản mới nhất trước, trong văn bản theo trang). Khi `con_nua` là true thì kèm `bo_qua_tiep` = `bo_qua` + số đoạn vừa trả, để gọi lại đúng chỗ.
- `bo_qua` không phải số nguyên ≥ 0 thì trả lỗi "bo_qua cần là số nguyên từ 0." như các lỗi tham số khác; `bo_qua` vượt số đoạn khớp thì `doan` rỗng, `con_nua` false.
- Không đổi độ dài đoạn (600 ký tự) và số đoạn mỗi lần (12).
- Hướng dẫn cho Claude (`docs/claude-project-instructions.md`, skill `/dautu-ma`): câu hỏi vay ai, bao nhiêu thì tìm cụm cụ thể trước ("vay và nợ thuê tài chính", tên ngân hàng), `con_nua` true thì gọi lại với `bo_qua_tiep` cho tới khi gặp thuyết minh vay; plugin tăng phiên bản.
- Kèm (quyết định của người làm, không đổi hành vi đã duyệt): tên tệp CafeF dạng `YYYYMMDD_-_<MÃ>_-_…` (một số báo cáo quý I) cũng cho ngày văn bản, như dạng `<MÃ>_YYYYMMDD`; khi đó không cần dựa vào `Year`.

Cách đã cân nhắc: `tu_trang` (tìm từ trang nào) — Claude không biết trước thuyết minh vay ở trang mấy và mỗi văn bản một khác, nên vẫn phải đoán; `bo_qua` đi tiếp chắc chắn. Tăng giới hạn 12 đoạn — câu trả lời của công cụ dài ra cho mọi câu hỏi, kể cả câu không cần.

## Bổ sung 20/12/2026: trang quét nằm ngang

- Các bảng in khổ ngang (kết quả kinh doanh của VIC, nhiều thuyết minh) được quét xoay 90°, nên OCR ra chữ rác. Đếm ngày 20/12/2026: khoảng 1.074/13.260 trang đã lưu, ở 116/341 văn bản. Cả 40 trang thử ở 8 văn bản đều cần xoay 90° theo chiều kim đồng hồ.
- Trang có từ 40 từ mà dưới 10% là từ tiếng Việt thường gặp thì đọc lại sau khi xoay: theo chiều kim đồng hồ, ngược chiều, rồi lộn ngược. Chỉ nhận bản xoay đạt ít nhất 12% và gấp đôi bản đầu; không bản nào đạt thì giữ bản đầu (trang tiếng Anh, chữ ký).
- Áp dụng cho mọi nơi dùng OCR (`insights/ocr.py`): văn bản công bố, ý kiến kiểm toán, giao dịch nội bộ, số liệu ngân hàng.
- `python -m investment_agent.cli filings-reread --data-dir data`: tải lại các văn bản đã lưu có trang hỏng, chỉ đọc lại những trang đó, giữ nguyên phần còn lại của bản ghi và đánh dấu `doc_lai`. Chạy tay, mỗi văn bản một lần.

## Bổ sung 20/12/2026 (3): trang tiếng Anh

- Lượt `filings-reread` đầu tiên sửa 985/1.316 trang hỏng. Trong 331 trang còn lại có nhiều trang tiếng Anh hoặc song ngữ đọc tốt nhưng bị xếp nhầm, và bảng nằm ngang của báo cáo tiếng Anh (GAS, PNJ, NT2) xoay ra đọc được nhưng bị loại vì không có từ tiếng Việt.
- Từ tiếng Anh thường gặp nay cũng được đếm khi trang có từ ba từ khác nhau trở lên. Ngưỡng 10% và 12% giữ nguyên.
- `doc_lai` ghi thêm `cach` (2 là có tiếng Anh). Tệp đã đọc lại theo cách cũ mà còn trang hỏng thì được đọc thêm một lần.

## Bổ sung 20/12/2026 (2): thử lại khi rớt mạng

- Tối 18 và 19/12/2026, `filings-sync`, `esop-news-sync`, `holders-sync`, `price-history-sync` báo lỗi cả bước vì một vài địa chỉ hết giờ hoặc rớt kết nối. Bốn bước này nay hỏi lại sau 2 rồi 5 giây khi hết giờ, rớt kết nối, 429 hay 5xx (`with_retries` trong `market/leading.py`, cùng quy tắc với vĩ mô); câu trả lời khác (404…) là cuối cùng.
- Hai địa chỉ liên tiếp hỏng cả ba lần thì coi là nguồn sập: các địa chỉ sau chỉ hỏi một lần cho tới khi có địa chỉ trả lời, để lượt 20:00 không kéo dài hàng giờ.
- Tải tệp: mỗi lần chờ im lặng tối đa 60 giây (trước là 180), nên ba lần thử vẫn vừa phần thời gian đã dành cho mỗi tệp.

## Bổ sung 20/12/2026 (4): cảnh báo chữ số OCR và trang hỏng

- Chủ sở hữu yêu cầu 20/12/2026. Văn bản công bố không có trang web riêng, nên cảnh báo nằm ở MCP (`van_ban_cong_bo`, `thuyet_minh_gian_tiep`) và khối "Thuyết minh gián tiếp" trên Hồ sơ mã.
- `reading(record)` trong `market/filings.py` tính lúc xem, không ghi vào kho: `ban_quet` (tất cả, một phần, không, không rõ), `trang_chua_doc` (OCR không ra chữ), `trang_kho_doc` (gần như không có từ thông dụng: chữ nhiễu, hoặc chỉ có tên và số).
- Tìm theo từ khóa: mỗi đoạn ghi `ban_quet`, đoạn ở trang khó đọc có `trang_kho_doc`; `chua_tim_het` liệt kê văn bản còn trang chưa đọc được hoặc khó đọc, kể cả khi không có đoạn nào khớp.

## Bổ sung 20/12/2026 (5): thứ tự đọc và 1.024 văn bản chờ

Chủ sở hữu duyệt 20/12/2026. Hôm đó 1.024 văn bản chờ của 59 mã; các đêm 15–17/12 bước này đọc đủ 20 tệp chỉ trong 8–12 phút.

- **Bỏ tệp quá cũ:** tệp trên trang công ty không có ngày, mà nhãn và tên tệp chỉ ghi năm trước 2026 thì không đọc. Có ghi năm 2026 (ví dụ "nhiệm kỳ 2021-2026") hoặc không ghi năm thì giữ. Tệp đã lưu không bị xóa.
- **Thứ tự nhóm:** báo cáo tài chính, báo cáo quản trị, nghị quyết và quyết định, thủ tục họp (tài liệu họp, thư mời, phiếu biểu quyết, ngày đăng ký cuối cùng), cuối cùng là tệp không có ngày lẫn năm. Nhóm tính từ tiêu đề; tiêu đề có chữ "nghị quyết" luôn là nghị quyết. Trong mỗi nhóm vẫn xoay vòng theo mã, mới nhất trước.
- **60 tệp mỗi đêm**, vẫn 25 phút; một tệp vẫn chỉ bắt đầu khi còn ít nhất 10 phút.
- **Tin VNDirect:** chỉ hỏi bốn loại tin cần dùng và lật trang tới hết. Trước đây lấy 100 tin mới nhất của mọi loại, nên 21 mã bị thiếu tin cũ. Một trang sau lỗi thì giữ các trang trước và ghi `page_errors`.
- `pending_groups` trong kết quả đếm phần còn chờ theo nhóm. `filings-sync --limit <số tệp> --minutes <phút>` để chạy bù bằng tay ban ngày; không chạy cùng lúc với lượt 20:00 vì hai bên cùng ghi `_state.json`.
- Sửa nhãn (20/12/2026, sau lượt chạy bù): lượt đọc ghi vào `trang_chua_doc` mọi trang ít chữ có dấu, nên trang tiếng Anh và trang bìa đọc tốt cũng bị báo là chưa đọc được. Trong 522 văn bản có 325 trang như vậy, chỉ 7 trang thật sự trống. Nay lúc xem chỉ báo trang không có từ nào; kho không đổi.

## Bổ sung 20/12/2026 (6): bảng tên quét nằm ngang

- Danh sách người có liên quan hầu như chỉ có tên và địa chỉ, nên dù xoay đúng chiều vẫn không đủ từ thông dụng: bảng nằm ngang không được xoay, còn danh sách đứng thẳng đọc tốt vẫn bị ghi khó đọc.
- Với trang ít từ thông dụng, nay xét thêm độ tin cậy trung bình Tesseract báo cho các từ từ ba chữ cái trở lên (cần ít nhất mười từ). Đo 95 trang của 40 văn bản ở cả bốn chiều: chiều sai cao nhất 40; bảng nằm ngang xoay đúng 55–73; trang đứng rõ 80–95.
- Từ 50 trở lên là đúng chiều, lấy chữ của chiều đó. Từ 70 trở lên là đọc rõ: ghi vào `trang_ro` và không báo `trang_kho_doc` nữa. Giữa 50 và 70 vẫn báo khó đọc vì còn nhiều lỗi chữ.
- `doc_lai.cach` là 3; `filings-reread` đọc lại một lần các trang khó đọc của tệp đã lưu.

## Bổ sung 20/12/2026 (7): không đọc giấy tờ họp

- Chủ sở hữu quyết định 20/12/2026: không đọc nhóm thủ tục họp (tài liệu họp, dự thảo, thư mời, phiếu biểu quyết, thông báo ngày đăng ký cuối cùng). Kết quả của cuộc họp nằm ở nghị quyết, vẫn đọc như cũ. Tệp đã lưu không bị xóa.
- `paperwork` trong kết quả `filings-sync` đếm số tệp bị bỏ theo quy tắc này.
- Lượt chạy bù bị ngắt giữa chừng ba lần vì trang PDF vẽ xong không được đóng ngay: bộ dọn rác của Python đóng chúng từ luồng khác trong lúc PDFium đang vẽ. Nay `_pgm` tự đóng trang và ảnh ngay sau khi vẽ.

## Bổ sung 20/12/2026 (8): đọc trọn một trang

- Chủ sở hữu duyệt 20/12/2026 sau khi đối chiếu 9 văn bản với PDF gốc: số tiền, tỷ lệ, ngày đều khớp, nhưng một đoạn trích dừng ở "đồng ý sử dụng các tài sản dưới đây để đảm bảo" trong khi câu ngay sau là "Cấp tín dụng không có bảo đảm".
- Mỗi văn bản trong danh sách và mỗi đoạn khớp có `van_ban_id`. `van_ban_cong_bo(ma, van_ban_id=…, trang=…)` trả nguyên chữ của một trang (`chu`), kèm `so_trang`, `con_trang_sau`, `ban_quet`, `nguon`; trang OCR không ra chữ có `trang_chua_doc`, trang khó đọc có `trang_kho_doc`. Có hai tham số này thì bỏ qua từ khóa và bộ lọc.
- Mỗi lần một trang (trang dài nhất trong kho 6.221 ký tự). Thiếu một trong hai tham số, sai số trang hoặc không có văn bản: `thieu: true` kèm lý do.
- Hướng dẫn Claude mở trọn trang trước khi trả lời về điều khoản, điều kiện, bảo đảm, số tiền hay ngày; câu còn dở cuối trang thì mở trang sau.

## Bổ sung 20/12/2026 (9): tệp nguồn từ chối

- Chủ sở hữu duyệt 20/12/2026: tệp trả lời 403 hoặc 404 không tính là lỗi của bước `filings-sync`. Trước đây cả bước báo lỗi ba đêm, rồi tệp bị bỏ hẳn mà không ghi lý do.
- `_state.json` ghi `refused` ("nguồn không cho tải (403)" hoặc "nguồn không còn tệp (404)") và `refused_at`; kết quả của bước liệt kê các tệp bị từ chối đêm đó trong `refused`. Sau 30 ngày hỏi lại một lần, không giới hạn số lần.
- Lỗi khác (hết giờ, rớt kết nối, 5xx, 401, PDF hỏng) giữ như cũ: tính là lỗi, tối đa 3 đêm.

## Bổ sung 27/12/2026: đọc bù lượt 08:30 trong mùa báo cáo

- Chủ sở hữu duyệt 27/12/2026, sau buổi diễn tập đêm cao điểm: 59 mã cùng có báo cáo thì một đêm đọc được 11 báo cáo, còn chờ 45 (khoảng 5–6 đêm).
- Lượt chạy trước 12:00 gọi `filings-sync --catch-up` (tối đa 25 phút, cùng thứ tự đọc), trước Kho toàn văn BCTC. Chỉ đọc trong mùa báo cáo (ngày thứ 10 đến
  60 sau khi hết quý) và khi lượt đọc gần nhất còn tệp chờ (`data/filings-waiting.json`); nếu không thì bỏ qua, không gọi nguồn nào.
- Nhật ký ghi tên riêng `filings-catch-up`, để một buổi sáng bỏ qua không che chuỗi lỗi của `filings-sync` buổi tối.
- Tệp lỗi vẫn được thử tối đa 3 lần; trong mùa, lần thử buổi sáng cũng được tính.

## Bổ sung 02/01/2027: 40 phút trong mùa, đọc bù sáng cả năm

- Chủ sở hữu duyệt 02/01/2027, sau khi phát lại hai mùa bằng ngày đăng (CafeF) và số trang thật qua chính hàng đợi này, đồng hồ giả: dò nguồn khoảng 300 giây
  một lượt, OCR 0,87 giây một trang (đo trên 5 báo cáo quý 3/2026). Kết quả khớp các đêm bận đầu tháng 12 (khoảng 920 giây, 9–17 tệp).
- **Lượt 20:00 trong mùa báo cáo chạy tối đa 40 phút** (ngoài mùa vẫn 25; lượt sáng vẫn 25; `--minutes` ghi tay thì theo số đó). Một tệp vẫn chỉ bắt đầu khi còn
  ít nhất 10 phút. Đọc ngay trong tối: quý 3/2026 từ 37 lên 54 trên 57 báo cáo; quý 2 và bán niên từ 73 lên 97 trên 104.
- **Đọc bù 08:30 chạy cả ngoài mùa** khi lượt gần nhất còn tệp chờ, vì báo cáo năm đã kiểm toán đăng cuối tháng 3, sau khi mùa quý 4 kết thúc ngày 01/03. Không
  đọc bù thì báo cáo bán niên có tệp chậm 3 ngày. Không còn tệp chờ thì vẫn bỏ qua, không gọi nguồn nào. Thay cho "chỉ đọc trong mùa" ở phần 27/12/2026.
- Cách khác đã bỏ: giảm mức giữ chỗ 10 phút xuống 3 phút (45 trên 57, và tệp dài dễ bị dừng giữa chừng).
- Chưa đo: CafeF chậm hay từ chối khi nhiều người cùng tải.

## Bổ sung 27/12/2026 (2): mã đang nắm giữ đọc trước

- Chủ sở hữu duyệt 27/12/2026: thứ tự nhóm và xoay vòng theo mã giữ nguyên; trong mỗi vòng, tệp của mã đang nắm giữ đọc trước, rồi mới nhất trước.
  Áp dụng cho cả lượt 20:00 và lượt đọc bù 08:30.
- Danh sách đang nắm đọc từ sổ trên máy, chỉ để xếp thứ tự: không ghi vào nhật ký, `data/` hay gửi đi đâu. Không đọc được sổ thì dùng thứ tự cũ và kết
  quả ghi `held_first: false`.
