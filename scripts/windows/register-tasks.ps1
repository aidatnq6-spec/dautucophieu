# Show (default) or register (-Register) the scheduled tasks for the current user: the after-close run and the
# app auto-update (latest origin/main every 10 minutes, see update-app.ps1).
# Registration refuses to proceed until configuration exists; it touches no other scheduled task.
# -Only <name> registers that one task and leaves the others as they are.
param([switch]$Register, [switch]$Unregister, [string]$Only)
. (Join-Path $PSScriptRoot 'common.ps1')
# Every task starts through run-hidden.py with pythonw.exe: no terminal window opens over the work on screen (27/12/2026).
# The machine's own pythonw.exe, not the one in .venv: that one ends every process it started when it ends, the application
# update-app.ps1 has just restarted among them.
$launcher = Join-Path (& (Get-RepoPython) -c 'import sys; print(sys.base_prefix)') 'pythonw.exe'
$hidden = "`"$(Join-Path $PSScriptRoot 'run-hidden.py')`" powershell.exe"
$name = 'InvestmentAgent-AfterClose'
$script = Join-Path $PSScriptRoot 'run-after-close.ps1'
$argument = "$hidden -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$script`""
$times = @('08:30', '15:30', '20:00')
$updateName = 'InvestmentAgent-Update'
$updateArgument = "$hidden -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$(Join-Path $PSScriptRoot 'update-app.ps1')`""
$alertsName = 'InvestmentAgent-Alerts'
$alertsArgument = "$hidden -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$(Join-Path $PSScriptRoot 'run-alerts.ps1')`""
$warName = 'InvestmentAgent-WarNews'
$warArgument = "$hidden -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$(Join-Path $PSScriptRoot 'run-war-news.ps1')`""
$mcpName = 'InvestmentAgent-McpRemote'
$mcpArgument = "$hidden -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$(Join-Path $PSScriptRoot 'run-mcp-remote.ps1')`""
$chatName = 'InvestmentAgent-TelegramChat'
$chatArgument = "$hidden -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$(Join-Path $PSScriptRoot 'run-telegram-chat.ps1')`""

if ($Unregister) {
    foreach ($n in $name, $updateName, $alertsName, $warName, $mcpName, $chatName) {
        if (Get-ScheduledTask -TaskName $n -ErrorAction SilentlyContinue) { Unregister-ScheduledTask -TaskName $n -Confirm:$false }
    }
    Write-Host "Đã gỡ $name, $updateName, $alertsName, $warName, $mcpName và $chatName (nếu có)."
    return
}

Write-Host "Tác vụ: $name"
Write-Host "Lệnh: $launcher $argument"
Write-Host "Kích hoạt: hằng ngày lúc $($times -join ', ') (giờ máy, cần đặt múi giờ Asia/Ho_Chi_Minh) và khi đăng nhập (chạy bù)."
Write-Host "Tác vụ: $updateName — 10 phút một lần và khi đăng nhập: khi main trên GitHub có bản mới thì kéo về, build và khởi động lại ứng dụng (chỉ khi thư mục đang ở main, không có thay đổi chưa commit)."
Write-Host "Tác vụ: $alertsName — 5 phút một lần từ 09:00 đến 16:35 mỗi ngày: cảnh báo giá trong phiên (ngoài phiên lệnh tự bỏ qua) và kiểm tra bản tin sau phiên đã gửi chưa."
Write-Host "Tác vụ: $warName — 5 phút một lần cả ngày: đọc tin chiến sự Trung Đông từ 5 báo, nhắc Telegram (đêm gom đến 06:00)."
Write-Host "Tác vụ: $mcpName — khi đăng nhập: chạy MCP dữ liệu công khai từ xa trên 127.0.0.1:8770 cho Tailscale Funnel (chỉ khi .env.local có MCP_REMOTE_SECRET), tự chạy lại khi dừng."
Write-Host "Tác vụ: $chatName — khi đăng nhập: nghe tin nhắn Telegram và trả lời tài khoản đã ghép ở Cài đặt (chỉ khi .env.local có TELEGRAM_BOT_TOKEN), tự chạy lại khi dừng."
if (-not $Register) { Write-Host 'Chưa đăng ký. Chạy lại với -Register sau khi cấu hình xong.'; return }

$calendars = @('data\trading-calendar.json', "config\trading-calendar-hose-$((Get-Date).Year).json")
$missing = @('.env.local') | Where-Object { -not (Test-Path -LiteralPath (Join-Path $script:RepoRoot $_)) }
if (-not ($calendars | Where-Object { Test-Path -LiteralPath (Join-Path $script:RepoRoot $_) })) { $missing += 'lịch giao dịch năm nay' }
if (-not (Test-Path -LiteralPath $launcher)) { $missing += "pythonw.exe ($launcher)" }
if ($missing) { throw "Chưa đủ cấu hình: $($missing -join ', ')" }
if ((Get-TimeZone).Id -ne 'SE Asia Standard Time') { throw 'Múi giờ máy không phải UTC+07 (SE Asia Standard Time); lịch chạy sẽ lệch.' }

# Nhắc chiến sự (02/01/2027): every 5 minutes all day; the command itself holds the night's news until 06:00.
if (-not $Only -or $Only -eq $warName) {
    $warAction = New-ScheduledTaskAction -Execute $launcher -Argument $warArgument -WorkingDirectory $script:RepoRoot
    $warTrigger = New-ScheduledTaskTrigger -Once -At (Get-Date).Date.AddMinutes(2) -RepetitionInterval (New-TimeSpan -Minutes 5)
    $warSettings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 4)
    Register-ScheduledTask -TaskName $warName -Action $warAction -Trigger $warTrigger -Settings $warSettings `
        -Description 'Nhắc chiến sự Trung Đông qua Telegram' -Force -ErrorAction Stop | Out-Null
    Write-Host "Đã đăng ký $warName. Nhật ký: logs\scheduler.log (dòng war-news)."
}
# Hỏi đáp qua Telegram (02/01/2027): one long-running process from logon, restarted every minute if it stops, never time-limited.
if (-not $Only -or $Only -eq $chatName) {
    $chatAction = New-ScheduledTaskAction -Execute $launcher -Argument $chatArgument -WorkingDirectory $script:RepoRoot
    $chatTrigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
    $chatSettings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1)
    Register-ScheduledTask -TaskName $chatName -Action $chatAction -Trigger $chatTrigger -Settings $chatSettings `
        -Description 'Hỏi đáp qua Telegram: trả lời tài khoản đã ghép' -Force -ErrorAction Stop | Out-Null
    Write-Host "Đã đăng ký $chatName. Nhật ký: logs\telegram-chat.log."
}
if ($Only) { return }

$action = New-ScheduledTaskAction -Execute $launcher -Argument $argument -WorkingDirectory $script:RepoRoot
$triggers = @($times | ForEach-Object { New-ScheduledTaskTrigger -Daily -At $_ }) + @(New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME)
# 120 minutes: recent 20:00 runs took 32-68; a night in the reporting season adds 6-12 for new reports and more filings (27/12/2026).
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 120)
$existing = [bool](Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue)
# -Force replaces our own task of the same name, so running -Register again updates it instead of failing.
Register-ScheduledTask -TaskName $name -Action $action -Trigger $triggers -Settings $settings -Description 'Bản tin sau phiên (chạy bù khi máy bật lại)' `
    -Force -ErrorAction Stop | Out-Null
Write-Host "$(if ($existing) { 'Đã cập nhật' } else { 'Đã đăng ký' }) $name. Máy tắt hoặc ngủ thì không bảo đảm chạy đúng giờ; lần bật sau sẽ chạy bù phiên gần nhất."

$updateAction = New-ScheduledTaskAction -Execute $launcher -Argument $updateArgument -WorkingDirectory $script:RepoRoot
$updateTriggers = @((New-ScheduledTaskTrigger -Once -At (Get-Date).Date -RepetitionInterval (New-TimeSpan -Minutes 10)),
    (New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME))
$updateSettings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 20)
Register-ScheduledTask -TaskName $updateName -Action $updateAction -Trigger $updateTriggers -Settings $updateSettings `
    -Description 'Chạy bản mới nhất của main (kéo về, build, khởi động lại)' -Force -ErrorAction Stop | Out-Null
Write-Host "Đã đăng ký $updateName. Nhật ký: logs\update.log."

$alertsAction = New-ScheduledTaskAction -Execute $launcher -Argument $alertsArgument -WorkingDirectory $script:RepoRoot
$alertsTrigger = New-ScheduledTaskTrigger -Daily -At '09:00'
# A daily trigger repeating every 5 minutes from 09:00 to 16:35: the session's price alerts (each command skips outside the session,
# weekends and holidays), and after it the health check that sees a 15:30 brief which did not go out by 16:30.
$alertsTrigger.Repetition = (New-ScheduledTaskTrigger -Once -At '09:00' -RepetitionInterval (New-TimeSpan -Minutes 5) -RepetitionDuration (New-TimeSpan -Hours 7 -Minutes 35)).Repetition
$alertsSettings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 4)
Register-ScheduledTask -TaskName $alertsName -Action $alertsAction -Trigger $alertsTrigger -Settings $alertsSettings `
    -Description 'Cảnh báo giá trong phiên qua Telegram' -Force -ErrorAction Stop | Out-Null
Write-Host "Đã đăng ký $alertsName. Nhật ký: logs\scheduler.log (dòng price-alerts)."

# MCP dữ liệu công khai từ xa (27/11/2026): one long-running process from logon, restarted every minute if it stops, never time-limited.
$mcpAction = New-ScheduledTaskAction -Execute $launcher -Argument $mcpArgument -WorkingDirectory $script:RepoRoot
$mcpTrigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$mcpSettings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1)
Register-ScheduledTask -TaskName $mcpName -Action $mcpAction -Trigger $mcpTrigger -Settings $mcpSettings `
    -Description 'MCP dữ liệu công khai từ xa cho claude.ai (qua Tailscale Funnel)' -Force -ErrorAction Stop | Out-Null
Write-Host "Đã đăng ký $mcpName. Nhật ký: logs\mcp-remote.log."
