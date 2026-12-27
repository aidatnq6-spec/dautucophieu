# Lượt chạy bị dừng giữa chừng — thiết kế

Ngày: 29/11/2026. Chủ sở hữu chọn cách A (29/11/2026).

## Vì sao

Tối 28/11/2026, Windows dừng lượt 20:00 ở giới hạn 30 phút, ngay giữa `filings-sync`. Vì vậy `filings-sync`, bước sao lưu và dòng `finish` đều không chạy, và không ai biết. Tình trạng hệ thống chỉ báo khi **2 ngày liền không có lượt nào xong** ([2026-11-09-tinh-trang-he-thong-design.md](2026-11-09-tinh-trang-he-thong-design.md)). Một lượt bị dừng nằm giữa các lượt chạy xong thì lọt qua. Giới hạn đã được nâng lên 90 phút (`fix/lich-20h-qua-30-phut`), nhưng lượt chạy vẫn có thể dừng vì tắt máy, ngủ máy hoặc quá giờ.

Chủ sở hữu muốn hai điều:
1. **Báo sau khi bị dừng, với mọi lý do**, kể cả khi tự tắt máy hay cho máy ngủ. Tin nhắn ghi bước cuối cùng đã chạy.
2. **Nhắc trước khi tắt máy giữa chừng, và để chủ sở hữu chọn có tắt hay không.** Cách được chọn là chặn ngay trên màn hình tắt máy của Windows.

## Phần 1. Báo lượt bị dừng (Tình trạng hệ thống)

Thêm một vấn đề mới trong `health_report` ([system_health.py](../../../backend/src/investment_agent/services/system_health.py)). Vấn đề này đi qua cơ chế có sẵn: nhắn Telegram một lần khi xuất hiện, nhắn "Đã hồi phục" khi hết.

- **Một lượt** bắt đầu từ dòng `start pid=N` trong `logs/scheduler.log`. Lượt đó **xong** khi có dòng `finish exit=… pid=N` ở sau.
- **Lượt đang chạy** là lượt mới nhất chưa có `finish` và bắt đầu chưa quá 120 phút (bằng giới hạn của tác vụ; 90 phút cho tới 27/12/2026). Lượt này không bị tính là dừng.
- **Có vấn đề** khi lượt mới nhất, không kể lượt đang chạy, chưa xong. Vấn đề hết khi một lượt sau đó chạy xong.
- **Mã vấn đề:** `after-close-stopped`, nhãn "Lịch sau phiên". Nhãn này giống vấn đề "không xong trong 2 ngày" (`after-close`). Hai vấn đề có thể cùng xuất hiện.
- **Nội dung tin**, ví dụ: `⚠ Lịch sau phiên: lượt bắt đầu 20:00 28/11 bị dừng giữa chừng, bước cuối đã ghi là insider-docs-sync (tắt máy, máy ngủ hoặc quá 120 phút); các bước sau đó chưa chạy, lượt kế tiếp chạy lại từ đầu`.
- **Bước cuối đã ghi** là dòng cuối có tên bước của lượt đó, tức là trước dòng `start` kế tiếp. Không tính các dòng do tác vụ Alerts ghi xen vào (`price-alerts`, `thesis-check-price`, `health-check`). Đây là lựa chọn của người dựng. Tác vụ Alerts chạy 5 phút một lần trong khung 09:00–16:35 nên dòng của nó có thể chen vào giữa một lượt. Bước `health-check` của chính lượt sau phiên chạy ngay trước `finish`, nên bỏ nó không làm sai bước báo ra. Lượt không có dòng bước nào thì ghi "chưa ghi bước nào".
- **Khi nào báo:** `health-check` ở cuối lượt kế tiếp, hoặc lượt `health-check` 5 phút một lần trong khung 09:00–16:35. Ví dụ với tối 28/11: lượt chạy bù 06:52 sáng hôm sau sẽ báo. Lượt kế tiếp chạy xong thì vấn đề chuyển sang "Đã hồi phục".
- Trang Cài đặt đã liệt kê mọi vấn đề trong báo cáo nên không cần sửa giao diện. Nếu có ô "Lần chạy xong gần nhất" thì giữ nguyên.

## Phần 2. Chặn tắt máy khi đang chạy (cách A)

Một tiến trình nhỏ chạy kèm mỗi lượt sau phiên, gọi là `shutdown-guard`, viết bằng Python với `ctypes` của thư viện chuẩn, không thêm thư viện mới:

- `run-after-close.ps1` khởi động nó ngay sau dòng `start` và truyền vào `--pid $PID`. Tiến trình chạy nền và không chờ.
- Nó tạo một cửa sổ cấp cao nhất nhưng ẩn, rồi gọi `ShutdownBlockReasonCreate` với dòng chữ:
  `Investment Agent đang chạy lượt sau phiên (bắt đầu 20:00, bước filings-sync). Tắt máy lúc này sẽ dừng lượt chạy giữa chừng.`
  Dòng chữ được cập nhật bước hiện tại từ đuôi `scheduler.log`, khoảng 10 giây một lần.
- Khi nhận `WM_QUERYENDSESSION`, nó trả FALSE. Windows sẽ hiện màn hình "This app is preventing shutdown" với hai nút **Shut down anyway** và **Cancel**. Chọn Cancel thì máy chạy tiếp. Chọn Shut down anyway thì máy tắt, và Phần 1 sẽ báo sau.
- Nó gọi `SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)` để máy **không tự ngủ khi để không** trong lúc lượt chạy.
- Nó tự thoát và gỡ chặn khi tiến trình `--pid` kết thúc, kể cả khi bị Windows dừng vì quá giờ. Nó kiểm tra mỗi khoảng 5 giây. Nó cũng có giới hạn an toàn 130 phút (chủ sở hữu duyệt 27/12/2026, khi giới hạn tác vụ lên 120 phút; trước đó 100 phút), dài hơn giới hạn tác vụ để che trọn lượt chạy mà không giữ máy mãi.
- **Không bao giờ làm hỏng lượt chạy:** guard không khởi động được hay lỗi thì lượt chạy vẫn tiếp tục. `run-after-close.ps1` ghi một dòng `shutdown-guard exit=…` nếu không khởi động được; khởi động được thì không ghi gì, để không làm thêm dòng cho `parse_log`.

## Không làm (giới hạn của Windows)

- Không chặn được khi chủ sở hữu **chủ động** bấm Sleep, gập máy, giữ nút nguồn, mất điện, hay tắt máy bằng lệnh ép (`shutdown /f`, Windows Update tự khởi động lại). Các trường hợp này chỉ có tin báo sau của Phần 1.
- Không nhắn Telegram khi một lượt bắt đầu (cách B, chủ sở hữu không chọn).
- Không có công tắc trong Cài đặt (cách C, chủ sở hữu không chọn). Tùy chọn có tắt máy hay không chính là hai nút trên màn hình tắt máy.
- Không chạy lại các bước bị lỡ giữa chừng. Lượt kế tiếp chạy lại từ đầu như hiện nay.

## Các cách đã cân nhắc

- **A. Chặn trên màn hình tắt máy của Windows, kèm chặn máy tự ngủ.** Chủ sở hữu chọn cách này. Chủ sở hữu quyết định đúng lúc bấm tắt máy, và mỗi ngày không thêm tin nhắn nào.
- **B. Nhắn Telegram khi lượt bắt đầu.** Đơn giản hơn, nhưng mỗi ngày có ba đến bốn tin, và lúc bấm tắt máy không có gì hỏi lại.
- **C. Cả A và B, có công tắc trong Cài đặt.** Nhiều việc hơn mà không có thêm nhu cầu thật.

## Kiểm tra

- **Phần 1:** test `health_report` với các nhật ký mẫu:
  - lượt bị dừng rồi có lượt đang chạy (báo);
  - lượt bị dừng rồi có lượt xong (không báo);
  - lượt đang chạy chưa quá 120 phút (không báo);
  - lượt chưa xong đã quá 120 phút và không có lượt sau (báo);
  - dòng Alerts chen vào giữa (bước cuối đúng);
  - lượt không có dòng bước nào.
- **Phần 2:** test phần thuần Python, tách khỏi Windows API: ghép dòng chữ từ đuôi nhật ký, điều kiện thoát (pid hết, quá 130 phút). Test nội dung `run-after-close.ps1`: guard được khởi động ngay sau `start` và không chờ. Thử tay một lần trên máy: chạy guard, bấm Restart, thấy màn hình chặn, bấm Cancel.

## Phụ lục 29/11/2026: báo từng lượt bị dừng

Chủ sở hữu duyệt ngày 29/11/2026.

- **Mỗi lượt bị dừng là một vấn đề riêng.** Mã vấn đề gắn giờ bắt đầu của lượt theo giờ Việt Nam: `after-close-stopped:YYYY-MM-DDTHH:MM`.
- **Báo mọi lượt bị dừng tính từ lượt xong gần nhất**, không chỉ lượt mới nhất. Lượt thứ hai bị dừng được nhắn riêng, trong khi lượt thứ nhất vẫn ở trạng thái đang báo, không bị coi là đã hồi phục.
- **Có một lượt chạy xong thì tất cả cùng hết.** Tin "Đã hồi phục" ghi rõ từng lượt, ví dụ `Lịch sau phiên (lượt 20:00 28/11)`, thay vì in mã thô.
- **Các cách đã bỏ:**
  - So cả nội dung tin thay vì chỉ so mã: các vấn đề khác có số ngày trong nội dung nên sẽ bị nhắn lại mỗi ngày.
  - Chỉ đổi mã theo lượt mới nhất: lượt cũ sẽ bị báo nhầm là "đã hồi phục".
