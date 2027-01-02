# Restart the Telegram listener (InvestmentAgent-TelegramChat) so it runs the code update-app.ps1 just deployed (02/01/2027).
# A machine without the task, or with it disabled, is skipped.
. (Join-Path $PSScriptRoot 'common.ps1')
$task = Get-ScheduledTask -TaskName 'InvestmentAgent-TelegramChat' -ErrorAction SilentlyContinue
if ($null -eq $task) { Write-Host 'skip no-task'; exit 0 }
if ($task.State -eq 'Disabled') { Write-Host 'skip disabled'; return }
Stop-ScheduledTask -TaskName 'InvestmentAgent-TelegramChat' -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2
# The venv launcher's python.exe keeps a child that may outlive the task's stop: end every listener of this repository's code.
Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'investment_agent\.telegram_chat' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-ScheduledTask -TaskName 'InvestmentAgent-TelegramChat'
Write-Host 'restarted'
exit 0
