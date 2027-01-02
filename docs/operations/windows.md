# Vận hành trên Windows

Ứng dụng chạy cục bộ, chỉ nghe trên `127.0.0.1`. Không mở cổng ra Internet.

## Khởi động

1. Kiểm tra môi trường: `powershell -ExecutionPolicy Bypass -File scripts\windows\doctor.ps1`.
2. Tạo `.env.local` ở gốc kho từ `.env.example` (Git bỏ qua). Điền Firebase, `INTERNAL_API_TOKEN`, `INTERNAL_API_HMAC_SECRET`, `APP_ORIGIN=http://127.0.0.1:3000`, và tùy chọn `TELEGRAM_BOT_TOKEN`, `OPENROUTER_API_KEY`, `FRED_API_KEY` (khóa miễn phí của FRED cho số vĩ mô Mỹ; từ 19/12/2026 tệp CSV công khai hay bị từ chối 403). Không dán giá trị vào hội thoại hay tài liệu.
3. Build giao diện một lần: `npm --prefix apps/web run build`.
4. Chạy `scripts\windows\start-app.ps1`: khởi động API Python (cổng 8000) và Next.js (cổng 3000) trong cửa sổ ẩn. Script từ chối chạy nếu còn biến `INVESTMENT_E2E_AUTH`. Dừng bằng `scripts\windows\stop-app.ps1` (trả mã 0 cả khi tiến trình con của Python đã tự tắt theo tiến trình cha).

Dữ liệu cục bộ (`data\jobs.sqlite`, `data\deliveries.sqlite`, cache) nằm trong `data\`, Git bỏ qua. Firestore vẫn là nguồn sự thật của dữ liệu cá nhân.

Tùy chọn: cài Tesseract kèm dữ liệu tiếng Việt để đọc báo cáo ngân hàng dạng scan (xem README). `doctor.ps1` báo có hay chưa; không có thì file scan được báo "chưa cài Tesseract" và nhập tay.

## Lịch sau phiên

`scripts\windows\run-after-close.ps1` gọi `python -m investment_agent.cli scheduled-run` một lần:

- Giờ Việt Nam: 15:30 chạy phiên hôm nay; 20:00 chỉ chạy lại khi phiên đó chưa có bản tin đã phát hành (dữ liệu về muộn). Tối đa 2 lần cho một phiên. Bản tin chỉ phát hành khi mọi mã đang nắm có giá của đúng phiên đó; nguồn chưa cập nhật lúc 15:30 thì để khung sau.
- 08:30 sáng chỉ chạy bù phiên trước nếu phiên đó chưa có bản tin (ví dụ máy tắt buổi tối); không tạo bản tin mới cho phiên chưa giao dịch.
- Ngày nghỉ/cuối tuần không tạo phiên mới. Bản tuần/tháng tạo ở phiên giao dịch cuối của tuần/tháng theo lịch.
- Máy bật lại sau khi bỏ lỡ: chỉ chạy bù phiên gần nhất chưa có bản tin, đếm số phiên cũ bị bỏ lỡ; không gửi hàng loạt bản tin cũ.
- Khóa lease trong `data\jobs.sqlite` chặn hai tiến trình chạy cùng lúc.
- Telegram chỉ gửi tự động khi trong Cài đặt đã bật cả "Cho phép gửi" và "Gửi tự động theo lịch".

### Các bước tự động khác

Mỗi bước ghi một dòng `<thời điểm> <tên bước> exit=<mã>` vào `logs\scheduler.log`. Một bước lỗi không chặn các bước sau, kể cả khi bước đó in ra stderr. Mỗi bước chạy qua `investment_agent.jobs.step`: tối đa 10 phút (`market-sync` 15 phút, cảnh báo giá 4 phút); quá giờ thì bước bị dừng cùng các tiến trình con, ghi `exit=124 {"status": "timeout", ...}`, và các bước sau vẫn chạy. Dòng stderr cuối cùng của bước (tên và nội dung lỗi) được ghi thêm ở cuối dòng dạng `stderr: "…"`. Các bước mới nhất:

| Lệnh | Khi nào | Làm gì | Dữ liệu |
|---|---|---|---|
| `valuation-check-sync` | Từ lượt 20:00 | Đọc vốn hoá, P/E, P/B, số cổ phiếu của các mã theo dõi từ VNDirect để đối chiếu | `data\valuation-check\` |
| `bank-notes-sync` | Từ lượt 20:00, mỗi ngân hàng một lần một tuần | Đọc thuyết minh Vietcap (nợ theo nhóm, tiền gửi theo loại, CAR), mỗi lượt gọi cách nhau 10 giây; nguồn từ chối thì dừng, không thử lại | `data\bank-notes\` |
| `fundamentals-sync` | Mỗi lượt (các mã cũ nhất) | Làm mới báo cáo cơ bản VNDirect cho các mã đã quá hạn; nghỉ 1 giây giữa hai mã (khoảng nghỉ 15 giây cũ là cho giới hạn của Vnstock) | `data\fundamentals\` |
| `portfolio-alerts` | Mỗi lượt, sau mọi nguồn nó đọc (tối đa 15 phút) | Danh mục hôm nay: kế hoạch giải ngân, giao dịch nội bộ mới, kế hoạch sụt giảm (lấy toàn bộ lịch sử giá một lần cho mỗi mã) và luận điểm đầu tư (mọi điều kiện, trên số đã lưu) trong **một** tin Telegram. Tắt gửi tin vẫn lấy lịch sử giá và ghi trạng thái luận điểm | `data\trend-sources\`, `_no_prices.json`, `telegram_pending.json` |
| `wealth-alerts` | Mỗi lượt, sau khi lấy giá, NAV và giá vàng | Việc tài chính hôm nay: sổ tiết kiệm đáo hạn, hết lãi ưu đãi, bảo hiểm, cho thuê, Tháp tài sản (lớp chuyển giữa thiếu, đủ, vượt), góp vốn đều và kế hoạch tích sản trong **một** tin Telegram. Mỗi phần giữ quy tắc riêng; tin không gửi được thì xếp đầu hàng chờ và gửi trước ở lần sau | `data\alerts\*.json` và các bản ghi đã nhắc (chỉ trạng thái), `telegram_pending.json` |
| (trong `wealth-alerts`) | Mỗi lượt | Báo Telegram một lần cho mỗi khoản vay khi còn 90 ngày hoặc ít hơn là hết ưu đãi, kèm khoản trả trước và sau theo dư nợ hiện tại | `data\alerts\loans.json` (chỉ mã khoản vay và ngày) |
| `lights-check` | Mỗi lượt | Báo Telegram khi một chỉ báo của Bảng đèn đổi màu; màu thấy lần đầu chỉ được ghi nhớ | `data\alerts\lights.json` |
| `backup-drill` | Mỗi lượt, tự bỏ qua nếu chưa đủ 7 ngày | Khôi phục bản sao lưu mới nhất vào thư mục tạm rồi xóa | `data\alerts\restore-drill.json` |
| `rule-checks-sync` | Lượt 08:30, mỗi tháng tính một lần | Kiểm chứng quy tắc kỹ thuật: tải nến VN100 từ 2016 (VNDirect, khoảng 1,5 phút), chỉ giữ kết quả | `data\rule-checks.json` |
| `oil-shocks-sync` | Lượt 08:30, mỗi tháng tính một lần | Nhóm dầu khí khi dầu biến động mạnh: giá Brent từ FRED so với kho giá dài hạn, chỉ giữ kết quả | `data\oil-shocks.json` |
| `health-check` | Mỗi lượt và trong tác vụ `InvestmentAgent-Alerts` | Xem mục Tình trạng hệ thống bên dưới | `data\alerts\system-health.json` |
| `war-news` | Tác vụ riêng `InvestmentAgent-WarNews`, 5 phút một lần cả ngày | Đọc RSS của BBC, France 24, NPR, Tuổi Trẻ, Thanh Niên; nhắc Telegram khi ít nhất 2 báo cùng đưa một loại diễn biến chiến sự Trung Đông; 22:00–06:00 gom thành một tin lúc 06:00 | `data\alerts\war-news.json` |
| `market-moves` | Cùng tác vụ `InvestmentAgent-WarNews`, sau `war-news` | Nhắc Telegram khi dầu Brent đổi từ 5% so với ngày trước (đọc 15 phút một lần) hoặc vàng đổi từ 3% trong 24 giờ; 22:00–06:00 gom đến 06:00 | `data\alerts\market-moves.json` |

### Tình trạng hệ thống

`health-check` chỉ đọc tên bước và mã thoát trong nhật ký, không đọc nội dung bước in ra. Xem kết quả ở trang Cài đặt. Mỗi vấn đề được báo Telegram một lần và báo lại khi hồi phục. Các trường hợp bị coi là vấn đề:

- Một bước lỗi từ 2 lần liên tiếp.
- Lượt sau phiên gần nhất đã xong quá 2 ngày, hoặc nhật ký chưa có lượt nào.
- Dữ liệu cũ hơn hạn: giá VN-Index, Xu hướng 6 ngày; Vĩ mô, Lịch sự kiện 3 ngày; báo cáo Vnstock, báo cáo VNDirect, chỉ số ngành, đối chiếu định giá 4 ngày; thuyết minh ngân hàng 10 ngày.
- Diễn tập khôi phục thất bại, chưa chạy lần nào, hoặc lần gần nhất quá 14 ngày.

`health-check` cũng chạy trong `InvestmentAgent-Alerts` (09:00, 5 phút một lần, trong 6 giờ 5 phút, cùng `price-alerts` và `thesis-check --scope price`), nên vẫn phát hiện được khi lịch sau phiên ngừng chạy.

### Lịch giao dịch

Lịch tự động dùng `data\trading-calendar.json` nếu có, nếu không thì `config\trading-calendar-hose-<năm hiện tại>.json` (đã có năm 2026, xem `docs\decisions\market-rules.md`). File của năm hiện tại được đọc cùng file năm trước và năm sau, nếu có và nối liền nhau. Thiếu file năm hiện tại thì log ghi "chưa có lịch giao dịch HOSE <năm>". Bước `calendar-watch` đọc tin mới nhất của HOSE mỗi lượt và nhắn Telegram một lần khi có thông báo về lịch nghỉ hay lịch giao dịch của năm nay (và năm sau, từ tháng 12): chưa có file lịch thì nhắc tạo, đã có thì nhắc kiểm lại, vì HOSE có thể bổ sung ngày nghỉ giữa năm (như 24/11/2026, thông báo ngày 11/11/2026). Không đọc được tin HOSE thì `scheduler.log` ghi `source_error` kèm lý do, và từ ngày thứ hai Tình trạng hệ thống báo "Dò lịch giao dịch HOSE" để xem tay trên hsx.vn. File lịch luôn sửa tay theo thông báo gốc. Định dạng khi tự lập:

```json
{"version": "hose-2026", "source": "<đường dẫn thông báo chính thức>", "holidays": ["2026-09-02"], "first": "2026-01-02", "last": "2026-12-31"}
```

Thiếu file hoặc `source` rỗng/`synthetic` thì lệnh thoát mã 2 và không chạy gì. Mỗi năm cần thêm lịch mới khi HOSE công bố.

### Đăng ký tác vụ

```powershell
scripts\windows\register-tasks.ps1            # chỉ hiển thị kế hoạch
scripts\windows\register-tasks.ps1 -Register  # đăng ký cho người dùng hiện tại
scripts\windows\register-tasks.ps1 -Register -Only InvestmentAgent-WarNews  # chỉ tác vụ này
scripts\windows\register-tasks.ps1 -Unregister
```

Đăng ký yêu cầu `.env.local`, lịch giao dịch năm hiện tại và múi giờ máy UTC+07. Tác vụ dùng đường dẫn tuyệt đối, không truyền token qua tham số, chạy ẩn, `StartWhenAvailable` để chạy bù, và không sửa tác vụ khác. Tác vụ `InvestmentAgent-AfterClose` được chạy tối đa 120 phút, vì lượt 20:00 mất khoảng 17 phút trước khi tới `filings-sync`, mà bước này được chạy tới 30 phút (45 phút từ 02/01/2027, vì trong mùa báo cáo bước đọc 40 phút) (ngày 28/11/2026, giới hạn cũ 30 phút đã dừng lượt 20:00 ngay giữa `filings-sync`). Sau đó `audit-opinions-sync` (13/12/2026) chạy tới 25 phút; lượt 20:00 ngày 12/12/2026 xong lúc 20:31, nên vẫn dưới 90 phút (giới hạn lúc đó); từ 27/12/2026 là 120 phút, vì các lượt gần đây mất 32–68 phút và đêm cao điểm mùa báo cáo thêm khoảng 12 phút. Đổi giới hạn thì chạy lại `register-tasks.ps1 -Register`.

Cả sáu tác vụ chạy qua `scripts\windows\run-hidden.py` bằng `pythonw.exe` của bản Python trên máy (không phải bản trong `.venv`: bản đó tắt luôn ứng dụng mà tác vụ cập nhật vừa khởi động), nên không cửa sổ nào hiện lên (27/12/2026; trước đó Windows Terminal mở một cửa sổ mỗi 5 phút trước khi `-WindowStyle Hidden` có tác dụng). Mã thoát giữ nguyên; tác vụ bị dừng thì mọi tiến trình nó mở cũng dừng, tác vụ tự xong thì ứng dụng nó vừa khởi động chạy tiếp. Đổi bản Python hay chuyển thư mục thì chạy lại `register-tasks.ps1 -Register`.

Trong lúc lượt sau phiên đang chạy, `run-after-close.ps1` khởi động `investment_agent.jobs.shutdown_guard` chạy nền. Bấm Shut down hay Restart lúc này, Windows hiện màn hình "This app is preventing shutdown" với dòng chữ ghi giờ bắt đầu và bước đang chạy. Bấm **Cancel** để máy chạy tiếp, hoặc **Shut down anyway** để tắt (Tình trạng hệ thống sẽ báo lượt bị dừng sau đó). Máy cũng không tự ngủ khi để không trong lúc lượt chạy. Guard tự thoát khi lượt chạy kết thúc, chậm nhất sau 130 phút; guard lỗi thì lượt chạy vẫn tiếp tục và log ghi `shutdown-guard exit=1`. Windows không cho chặn khi chủ động bấm Sleep, gập máy, giữ nút nguồn, mất điện, `shutdown /f` hay Windows Update ép khởi động lại: các trường hợp đó chỉ có tin báo sau ([2026-11-29-luot-chay-bi-dung-design.md](../superpowers/specs/2026-11-29-luot-chay-bi-dung-design.md)). Máy tắt hoặc ngủ thì không bảo đảm đúng giờ.

Nhật ký: `logs\scheduler.log` chỉ ghi thời điểm, mã thoát và tóm tắt JSON (không có bí mật hay số liệu cá nhân).
- Ba bước chạy mỗi 5 phút (cảnh báo giá, luận điểm theo giá, tình trạng hệ thống) dùng `--quiet`. Kết quả không có gì mới (ngoài phiên, không kích hoạt, không gửi, tình trạng không đổi) thì không ghi. Lỗi, tin đã gửi và lượt đầu mỗi giờ luôn được ghi. Lượt tốt đầu tiên sau một lượt lỗi cũng được ghi (dấu trong `data/alerts/failed-steps/`), để hai lỗi cách quãng không bị đếm là hai lần liên tiếp (25/12/2026).
- Bước theo lịch đọc Firestore gặp lỗi mạng (DNS, không kết nối, quá 10 giây) thì đọc lại sau 5 rồi 15 giây; hết hai lần chờ thì các lần đọc sau trong cùng bước chỉ thử một lần. Lệnh ghi và trang web không thử lại. Dòng lỗi ghi loại lỗi gốc, ví dụ `Personal repository unavailable (DeadlineExceeded)`, không ghi nội dung.
- Đầu mỗi lượt sau phiên, `log-rotate` chuyển nhật ký sang `scheduler-YYYY-MM.log` khi dòng đầu thuộc tháng trước. Tệp mới mang theo 200 dòng cuối để Tình trạng hệ thống vẫn thấy lượt "finish" gần nhất. Giữ 6 tháng.
- Mỗi lần cổng tạm của Windows chạy hết vòng (65535 về 49152), Windows từ chối đúng một kết nối mới (lỗi 10055); gọi lại ngay là được. API, các bước theo lịch và máy chủ web thử lại một lần khi gặp đúng lỗi này, trước khi gửi gì nên không ghi trùng giao dịch (`net_retry.py`, `net-retry.ts`; 26/12/2026). Mỗi lần thử lại ghi một dòng vào `logs\net-retry.log`: giờ, tiến trình, kết quả. Chưa có tệp này nghĩa là chưa gặp lần nào. Kết nối gRPC của Firestore nằm ngoài phần này.

### Tự cập nhật ứng dụng

Tác vụ `InvestmentAgent-Update` (đăng ký cùng `register-tasks.ps1 -Register`) chạy `scripts\windows\update-app.ps1` 10 phút một lần và khi đăng nhập. Khi `main` trên GitHub có commit mới: kéo về (chỉ fast-forward), cài lại thư viện nếu `backend/requirements.lock`, `backend/pyproject.toml` hoặc `apps/web/package-lock.json` đổi, build giao diện, rồi khởi động lại API và web bằng `start-app.ps1`. Khi một lượt `run-after-close.ps1` (08:30, 15:30, 20:00, đăng nhập) đang chạy thì không cập nhật gì, ghi `skip after-close`, và lượt 10 phút đầu tiên sau khi lượt đó kết thúc làm nốt.

- Chỉ chạy khi thư mục đang ở nhánh `main` và không có thay đổi chưa commit; đang làm trên nhánh khác thì bỏ qua.
- Build lỗi thì quay về commit trước, build lại và khởi động bản đó.
- Nhật ký: `logs\update.log`, một dòng mỗi lần có cập nhật, bỏ qua hoặc lỗi.

### Hỏi đáp qua Telegram

Tác vụ `InvestmentAgent-TelegramChat` chạy từ lúc đăng nhập (`run-telegram-chat.ps1`, `python -m investment_agent.telegram_chat`), chờ tin nhắn gửi cho bot và trả lời bằng số của ứng dụng trên máy. `update-app.ps1` khởi động lại nó cùng ứng dụng (`telegram-chat=restarted` trong `logs\update.log`). Thiết kế: [spec](../superpowers/specs/2027-01-02-hoi-dap-telegram-design.md).

1. Đăng ký một lần: `scripts\windows\register-tasks.ps1 -Register -Only InvestmentAgent-TelegramChat`, rồi chạy tác vụ (hoặc đăng nhập lại).
2. Ghép tài khoản: Cài đặt → Hỏi đáp qua Telegram → Tạo mã ghép, rồi nhắn mã cho bot trong chat riêng hoặc trong nhóm chỉ có bạn và bot.
3. Nhắn một mã, `/menu`, hoặc bấm nút. Nhóm có người khác thì bot không đưa số nào.
4. Trong nhóm, Telegram chỉ cho bot thấy lệnh `/…`; muốn bot đọc câu gõ thường thì đặt bot làm quản trị viên của nhóm.

- Tin thoại: bot nghe bằng Whisper trên card đồ họa của máy (tiến trình `investment_agent.speech_worker`, tự tắt sau 10 phút không dùng). Bot báo "Chưa nghe được" thì card đang bận, hoặc thiếu mô hình `Systran/faster-whisper-large-v3` trong kho Hugging Face của tài khoản Windows này.
- Câu bot chưa hiểu: dạy ở Cài đặt → Hỏi đáp qua Telegram; đầu mỗi tháng bot nhắc một lần nếu còn câu chờ.
- Mất điện thoại hoặc tài khoản Telegram: bấm **Bỏ ghép**.
- Bot không trả lời: xem Tình trạng hệ thống và `logs\telegram-chat.log` (`http_409` là có chương trình khác đang đọc tin của cùng bot, `http_401` là token sai).

## Dừng

- Dừng lịch: `register-tasks.ps1 -Unregister`.
- Dừng Telegram: tắt "Cho phép gửi" trong Cài đặt hoặc xóa `TELEGRAM_BOT_TOKEN`. Dừng riêng phần hỏi đáp: bấm "Bỏ ghép".
- Dừng AI: giữ chính sách AI ở trạng thái chưa duyệt hoặc xóa `OPENROUTER_API_KEY`.
- Dừng ứng dụng: kết thúc tiến trình `python.exe` (investment_agent.api.app) và `node.exe` (next start) trong Task Manager.
