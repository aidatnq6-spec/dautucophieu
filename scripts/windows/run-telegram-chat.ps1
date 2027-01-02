# Hoi dap qua Telegram (02/01/2027): wait for messages to the bot and answer the paired account.
# Started by the InvestmentAgent-TelegramChat task at logon; without TELEGRAM_BOT_TOKEN in .env.local it stops.
. (Join-Path $PSScriptRoot 'common.ps1')
$log = Join-Path $script:RepoRoot 'logs\telegram-chat.log'
New-Item -ItemType Directory -Force -Path (Split-Path $log) | Out-Null
Import-LocalEnv
# Steps must not stop on a stderr line (Windows PowerShell 5.1 under 'Stop'); see run-after-close.ps1.
$ErrorActionPreference = 'Continue'
if (-not $env:TELEGRAM_BOT_TOKEN) { "$(Get-Date -Format o) skip: chua co TELEGRAM_BOT_TOKEN trong .env.local" | Add-Content -LiteralPath $log -Encoding UTF8; return }
$env:INVESTMENT_DATA_DIR = Join-Path $script:RepoRoot 'data'
$python = Get-RepoPython
"$(Get-Date -Format o) start" | Add-Content -LiteralPath $log -Encoding UTF8
& $python -W ignore -m investment_agent.telegram_chat 2>$null
"$(Get-Date -Format o) stop exit=$LASTEXITCODE" | Add-Content -LiteralPath $log -Encoding UTF8
