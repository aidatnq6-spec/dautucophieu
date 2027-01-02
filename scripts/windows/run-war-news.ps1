# Nhac chien su: Task Scheduler calls this every 5 minutes, day and night (register-tasks.ps1, InvestmentAgent-WarNews). Nothing new prints
# nothing and is not logged, except on the first wake-up of each hour.
. (Join-Path $PSScriptRoot 'common.ps1')
$log = Join-Path $script:RepoRoot 'logs\scheduler.log'
New-Item -ItemType Directory -Force -Path (Split-Path $log) | Out-Null
Import-LocalEnv
$python = Get-RepoPython
$ErrorActionPreference = 'Continue'
$data = Join-Path $script:RepoRoot 'data'
$wn = & $python -W ignore -m investment_agent.jobs.step --timeout 140 --quiet war-news --data-dir $data 2>$null
if ($wn) { "$(Get-Date -Format o) war-news exit=$LASTEXITCODE $wn" | Add-Content -LiteralPath $log -Encoding UTF8 }
# Gia dau, vang bien dong manh: after the headlines, so a move can stand beside them. Both limits fit the task's 4 minutes.
$mm = & $python -W ignore -m investment_agent.jobs.step --timeout 70 --quiet market-moves --data-dir $data 2>$null
if ($mm) { "$(Get-Date -Format o) market-moves exit=$LASTEXITCODE $mm" | Add-Content -LiteralPath $log -Encoding UTF8 }
