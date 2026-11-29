# Lượt chạy bị dừng — kế hoạch triển khai

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Báo qua Telegram khi một lượt sau phiên bị dừng giữa chừng, kèm bước cuối đã ghi. Trong lúc lượt đang chạy, giữ Windows không tắt máy (hiện màn hình Shut down anyway / Cancel) và không tự ngủ.

**Architecture:** Phần 1 là một hàm thuần đọc `scheduler.log` trong `services/system_health.py`. Hàm trả về vấn đề `after-close-stopped` mà `health_report` đã có sẵn đường đi. Phần 2 là module `jobs/shutdown_guard.py`: các hàm thuần (ghép dòng chữ, điều kiện thoát) tách khỏi vòng lặp Win32 qua `ctypes`. `run-after-close.ps1` khởi động module này chạy nền ngay sau dòng `start`.

**Tech Stack:** Python 3.11 (thư viện chuẩn, `ctypes`), PowerShell 5.1, pytest.

**Spec:** [docs/superpowers/specs/2026-11-29-luot-chay-bi-dung-design.md](../superpowers/specs/2026-11-29-luot-chay-bi-dung-design.md)

## Global Constraints

- Không thêm thư viện mới, chỉ dùng thư viện chuẩn và `ctypes`.
- Lượt đang chạy được tính tới **90 phút**, bằng giới hạn của tác vụ. Guard tự thoát chậm nhất sau **100 phút**.
- Dòng của tác vụ Alerts không tính là bước: `price-alerts`, `thesis-check-price`, `health-check`.
- Mã vấn đề là `after-close-stopped`, nhãn `Lịch sau phiên`.
- Guard lỗi thì lượt chạy vẫn tiếp tục. Guard khởi động được thì không ghi dòng nào vào `scheduler.log`.
- Giờ hiển thị theo giờ Việt Nam (UTC+07), dạng `HH:MM dd/mm`.
- Commit một dòng tiếng Anh. Chạy toàn bộ test backend trước mỗi commit.

## Review Focus

1. **Nhật ký sau khi xoay vòng tháng chỉ còn 200 dòng cuối.** Có thể còn dòng `finish` mà mất dòng `start` tương ứng. `finish` không có `start` thì bỏ qua, không thành vấn đề. Test: `test_a_finish_without_its_start_is_not_a_run` (Task 1).
2. **Lượt đang chạy đã ghi `health-check` nhưng chưa ghi `finish`.** Lượt này không được tự báo mình bị dừng. Đã có trong test "lượt đang chạy chưa quá 90 phút" (Task 1).
3. **Dòng `exit=` không có tên bước** (dòng tóm tắt của `scheduled-run`) phải được coi là bước tên `scheduled-run`, như `parse_log`. Test: `test_the_bare_summary_line_counts_as_the_scheduled_run_step` (Task 1).
4. **Guard được khởi động với một pid đã kết thúc** (lượt chạy rất nhanh). Guard phải thoát ngay, không giữ máy. Test: `test_the_guard_leaves_at_once_when_its_run_is_gone` (Task 2).
5. **Dòng `start` có ký tự BOM hoặc giây có 7 chữ số lẻ** (định dạng `Get-Date -Format o`). Phải đọc được bằng `_when`. Các nhật ký mẫu trong Task 1 dùng đúng định dạng 7 chữ số `2026-11-28T20:00:02.0011390+07:00`.

---

### Task 1: Vấn đề `after-close-stopped` trong Tình trạng hệ thống

**Files:**
- Modify: `backend/src/investment_agent/services/system_health.py` (hằng số ở đầu tệp; gọi hàm mới ngay sau khối `after-close` trong `health_report`, quanh dòng 393)
- Test: `backend/tests/services/test_system_health.py`
- Modify: `docs/superpowers/specs/2026-11-09-tinh-trang-he-thong-design.md` (thêm một dòng phụ lục trỏ tới spec mới)

**Interfaces:**
- Produces: `stopped_run_problem(lines: list[str], *, now: datetime) -> dict | None`, trả về `{"id": "after-close-stopped", "label": "Lịch sau phiên", "detail": str}` hoặc `None`.
- Hằng số: `RUN_LIMIT = timedelta(minutes=90)`, `ALERTS_STEPS = ("price-alerts", "thesis-check-price", "health-check")`.

- [ ] **Step 1: Viết test thất bại.** Các test gọi thẳng `stopped_run_problem(lines, now=NOW)`, với `lines` là danh sách dòng nhật ký dựng trong test. Dùng giờ `+07:00` có 7 chữ số lẻ. Đặt `NOW_RUN = datetime(2026, 11, 29, 0, 0, tzinfo=timezone.utc)` (07:00 giờ VN).
  - `test_a_run_stopped_before_a_run_in_progress_is_announced_with_its_last_step`: các dòng `2026-11-28T20:00:02.0011390+07:00 start pid=7`, `…20:16:55.4285671+07:00 insider-docs-sync exit=0 {}`, `…T06:52:06.9107985+07:00 start pid=9` (ngày 29), `…06:53:08.8109421+07:00 market-sync exit=0 {}`. Kết quả:
    `detail == "lượt bắt đầu 20:00 28/11 bị dừng giữa chừng, bước cuối đã ghi là insider-docs-sync (tắt máy, máy ngủ hoặc quá 90 phút); các bước sau đó chưa chạy, lượt kế tiếp chạy lại từ đầu"`, cùng với id và nhãn như phần Interfaces.
  - `test_a_stopped_run_followed_by_a_finished_one_is_over`: như trên, thêm `…06:58:00+07:00 finish exit=0 pid=9`. Kết quả `None`.
  - `test_a_run_in_progress_under_90_minutes_is_not_stopped`: chỉ có `start pid=9` lúc 06:00 VN và `health-check exit=0 {}`. Với `now` là 07:29 VN thì kết quả `None`.
  - `test_an_unfinished_run_past_90_minutes_with_none_after_is_stopped`: cùng các dòng như test trên, `now` là 07:31 VN. Kết quả khác `None`, `detail` bắt đầu bằng `"lượt bắt đầu 06:00 29/11"`. Bước cuối là `health-check`, vì sau `start` không có dòng nào khác. Xem Step 3 về cách bỏ dòng Alerts.
  - `test_alerts_lines_inside_a_run_are_not_its_last_step`: `start pid=7` lúc 15:30, `portfolio-alerts exit=0 {}`, `price-alerts exit=0 {}`, `thesis-check-price exit=0 {}`, `health-check exit=0 {}`, rồi `start pid=9`. Kết quả: `detail` chứa `"bước cuối đã ghi là portfolio-alerts"`.
  - `test_a_run_with_no_step_says_so`: `start pid=7`, rồi `start pid=9`. Kết quả: `detail` chứa `"chưa ghi bước nào"` thay cho cụm "bước cuối đã ghi là …".
  - `test_a_finish_without_its_start_is_not_a_run`: chỉ có `finish exit=0 pid=1`. Kết quả `None`.
  - `test_the_bare_summary_line_counts_as_the_scheduled_run_step`: `start pid=7`, `… exit=0 {}` (dòng không tên), rồi `start pid=9`. Kết quả: `detail` chứa `"bước cuối đã ghi là scheduled-run"`.
  - `test_health_report_lists_a_stopped_run`: dùng `healthy(tmp_path)` và `drilled(data)`, rồi ghi đè `scheduler.log` bằng các dòng của test đầu tiên dựng theo `stamp()` (`start pid=7` lúc `stamp(20)`, một bước lúc `stamp(19)`, `start pid=9` lúc `stamp(1)`, `finish exit=0 pid=5` lúc `stamp(30)`, để vấn đề "không xong trong 2 ngày" không bật). Kết quả: `"after-close-stopped"` có trong danh sách id của `report(data)["problems"]`.

- [ ] **Step 2: Chạy test, phải thấy đỏ.** Lệnh: `.venv/Scripts/python.exe -m pytest backend/tests/services/test_system_health.py -q -p no:warnings`. Kỳ vọng: báo lỗi import `stopped_run_problem`.

- [ ] **Step 3: Viết `stopped_run_problem`.**
  - Duyệt các dòng có dấu thời gian (bỏ BOM như `parse_log`).
  - Dòng `start pid=N` mở một lượt. Dòng `finish exit=… pid=N` đóng lượt có pid đó.
  - Các dòng khớp `_NAMED` hoặc `_BARE` (dòng không tên thì là `scheduled-run`) thuộc lượt đang mở gần nhất. Bỏ dòng có tên trong `ALERTS_STEPS`, bỏ `finish`.
  - **Riêng `health-check`:** chỉ bỏ khi lượt còn bước khác. Đó là trường hợp test 90 phút ở trên. Nói cách khác: lấy bước cuối không thuộc `ALERTS_STEPS`. Nếu không có, lấy bước cuối bất kỳ. Nếu vẫn không có, ghi "chưa ghi bước nào".
  - Lượt mới nhất chưa đóng và `now - start < RUN_LIMIT` là lượt đang chạy, loại ra.
  - Xét lượt mới nhất còn lại: chưa đóng thì trả về vấn đề, đã đóng thì trả `None`.
  - Giờ hiển thị: `start.astimezone(timezone(timedelta(hours=7))).strftime("%H:%M %d/%m")`.

- [ ] **Step 4: Gọi hàm trong `health_report`.** Ngay sau khối `after-close`: `if lines is not None and (stopped := stopped_run_problem(lines, now=aware)): problems.append(stopped)`.

- [ ] **Step 5: Chạy test, phải thấy xanh.** Chạy lệnh ở Step 2, rồi chạy toàn bộ: `.venv/Scripts/python.exe -m pytest backend/tests -q -p no:warnings`. Kỳ vọng: tất cả đạt.

- [ ] **Step 6: Thêm phụ lục vào spec Tình trạng hệ thống.** Một dòng: "Phụ lục 29/11/2026: một lượt bị dừng giữa chừng là vấn đề riêng `after-close-stopped`, xem 2026-11-29-luot-chay-bi-dung-design.md."

- [ ] **Step 7: Commit.** `feat: Tình trạng hệ thống announces an after-close run stopped midway, with the last step it logged`

### Task 2: `shutdown-guard` giữ Windows không tắt và không ngủ khi lượt đang chạy

**Files:**
- Create: `backend/src/investment_agent/jobs/shutdown_guard.py`
- Test: `backend/tests/jobs/test_shutdown_guard.py`
- Modify: `scripts/windows/run-after-close.ps1` (ngay sau dòng `start pid=` và `Get-RepoPython`. Guard cần `$python` nên đặt sau `$python = Get-RepoPython`, trước `log-rotate`.)
- Test: `backend/tests/test_scheduler_script.py`
- Modify: `docs/operations/windows.md` (đoạn "Đăng ký tác vụ": guard, màn hình chặn, các giới hạn)

**Interfaces:**
- Consumes: `ALERTS_STEPS`, `_NAMED`, `_BARE`, `_STAMP` từ `services/system_health.py` (Task 1).
- Produces:
  - `reason_text(lines: list[str], started: datetime) -> str`
  - `should_leave(*, run_alive: bool, started: datetime, now: datetime) -> bool`
  - `MAX_HOLD = timedelta(minutes=100)`
  - `main(argv: list[str] | None = None) -> int`, dùng `python -m investment_agent.jobs.shutdown_guard --pid N --log <đường dẫn>`.

- [ ] **Step 1: Viết test thất bại.**
  - `test_the_reason_names_the_run_start_and_its_current_step`: các dòng `start pid=7` lúc 20:00 VN và `filings-sync exit=0 {}` (ở đây bước đang chạy được hiểu là bước mới nhất đã ghi, đủ dùng). Kết quả:
    `reason_text(lines, started) == "Investment Agent đang chạy lượt sau phiên (bắt đầu 20:00, bước filings-sync). Tắt máy lúc này sẽ dừng lượt chạy giữa chừng."`
  - `test_the_reason_before_any_step_leaves_the_step_out`: chỉ có dòng `start`. Kết quả: `"Investment Agent đang chạy lượt sau phiên (bắt đầu 20:00). Tắt máy lúc này sẽ dừng lượt chạy giữa chừng."`
  - `test_the_reason_reads_only_the_newest_run_and_skips_alerts_lines`: có hai dòng `start`. Lượt sau có `market-sync` rồi `price-alerts`. Kết quả: dòng chữ chứa `"bước market-sync"`.
  - `test_the_guard_leaves_at_once_when_its_run_is_gone`: `should_leave(run_alive=False, started=t, now=t)` trả về `True`.
  - `test_the_guard_stays_while_the_run_lives_and_leaves_after_100_minutes`: với `run_alive=True`, ở `t + 99 phút` là `False`, ở `t + 100 phút` là `True`.
  - `test_main_never_fails_the_run`: gọi `main(["--pid", "0", "--log", str(tmp_path / "missing.log")])` trên một máy không phải Windows, hoặc với pid không tồn tại. Kết quả trả về `0` ngay, không treo. Dùng `monkeypatch` để thay hàm kiểm pid thành luôn trả về False.
  - Trong `test_scheduler_script.py`, `test_the_shutdown_guard_starts_in_the_background_right_after_start`: dòng chứa `investment_agent.jobs.shutdown_guard` nằm sau dòng `start pid=` và trước dòng `log-rotate`. Dòng đó dùng `Start-Process` với `-WindowStyle Hidden`, không có `-Wait`, và truyền `--pid $PID`.

- [ ] **Step 2: Chạy test, phải thấy đỏ.** Lệnh: `.venv/Scripts/python.exe -m pytest backend/tests/jobs/test_shutdown_guard.py backend/tests/test_scheduler_script.py -q -p no:warnings`. Kỳ vọng: báo lỗi import module, và test kịch bản không tìm thấy dòng guard.

- [ ] **Step 3: Viết `shutdown_guard.py`.**
  - Hàm thuần `reason_text` và `should_leave` như phần Interfaces.
  - **Kiểm pid còn sống:** `OpenProcess(SYNCHRONIZE, …)` rồi `WaitForSingleObject(h, 0)`.
  - **Vòng lặp chính, chỉ khi `sys.platform == "win32"`:**
    - `RegisterClassW` và `CreateWindowExW` tạo một cửa sổ cấp cao nhất, không hiện. Không dùng `HWND_MESSAGE`, vì cửa sổ đó không nhận được `WM_QUERYENDSESSION`.
    - `ShutdownBlockReasonCreate(hwnd, text)`.
    - `SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)`.
    - Hàm xử lý cửa sổ trả `0` cho `WM_QUERYENDSESSION` (0x0011).
    - `SetTimer` mỗi 5 giây: đọc 400 dòng cuối của log, gọi `ShutdownBlockReasonCreate` lại khi dòng chữ đổi, và gọi `should_leave`. Cần thoát thì `ShutdownBlockReasonDestroy`, `SetThreadExecutionState(ES_CONTINUOUS)`, `PostQuitMessage`.
  - **Lấy giờ bắt đầu:** dòng `start pid=<--pid>` trong log. Không thấy thì dùng giờ guard khởi động.
  - **`main` bọc mọi lỗi:** in một dòng JSON `{"status": "error", "error": "<tên lỗi>"}` ra stderr và trả về `0`.

- [ ] **Step 4: Gọi guard từ `run-after-close.ps1`.**
  ```powershell
  # Lượt chạy bị dừng (owner, 29/11/2026): while this run lives, Windows asks before shutting down and does not sleep when idle.
  try { Start-Process -FilePath $python -ArgumentList @('-W','ignore','-m','investment_agent.jobs.shutdown_guard','--pid',$PID,'--log',"`"$log`"") -WindowStyle Hidden -ErrorAction Stop | Out-Null }
  catch { "$(Get-Date -Format o) shutdown-guard exit=1 {""status"": ""not_started""}" | Add-Content -LiteralPath $log -Encoding UTF8 }
  ```
  `-WindowStyle Hidden` chỉ ẩn cửa sổ console. Cửa sổ ẩn của guard vẫn nhận được thông báo tắt máy.

- [ ] **Step 5: Chạy test, phải thấy xanh.** Chạy lệnh ở Step 2, rồi toàn bộ test backend. Kỳ vọng: tất cả đạt.

- [ ] **Step 6: Thử tay trên máy.** Lệnh: `Start-Process notepad -PassThru` lấy một pid, rồi chạy `.venv\Scripts\python.exe -m investment_agent.jobs.shutdown_guard --pid <pid notepad> --log logs\scheduler.log`. Bấm Start rồi Restart: phải thấy màn hình "This app is preventing shutdown" với dòng chữ của guard. Bấm **Cancel**. Đóng notepad: guard phải thoát trong khoảng 5 giây. Ghi kết quả vào mô tả PR.

- [ ] **Step 7: Sửa `windows.md`.** Thêm một đoạn ngắn: guard làm gì, màn hình Shut down anyway / Cancel, và những trường hợp không chặn được (chủ động Sleep, gập máy, giữ nút nguồn, mất điện, `shutdown /f`, Windows Update ép khởi động lại).

- [ ] **Step 8: Commit.** `feat: shutdown-guard holds back Windows shutdown and idle sleep while an after-close run is going`

### Sau cùng

- [ ] Chạy `verify.ps1`. Đạt thì merge vào main, push, rồi chạy `update-app.ps1`.
- [ ] Tối nay sau 20:00, kiểm tra trong `scheduler.log` có dòng `filings-sync` và `finish`, và không có dòng `shutdown-guard exit=1`.
