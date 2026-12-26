# One run of the browser tests with its own servers. E2E_LANE = "2/3" runs the second of three parts (verify.ps1, side by side): its own
# ports, build folder and results folder, so the parts share nothing; without it every test runs on 3100 and 8765 as before.
param([Parameter(ValueFromRemainingArguments = $true)][string[]]$PlaywrightArgs)

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$web = Join-Path $repo 'apps\web'
$python = Join-Path $repo '.venv\Scripts\python.exe'
$playwright = Join-Path $web 'node_modules\.bin\playwright.cmd'
if (-not (Test-Path -LiteralPath $python)) { throw "Missing $python" }
if (-not (Test-Path -LiteralPath $playwright)) { throw "Missing Playwright; run npm ci in apps/web." }

$env:FIREBASE_OWNER_UID = 'e2e-owner'
$env:INTERNAL_API_TOKEN = [guid]::NewGuid().ToString('N')
$env:INTERNAL_API_HMAC_SECRET = [guid]::NewGuid().ToString('N')
$lane = if ($env:E2E_LANE -match '^([1-9])/[1-9]$') { [int]$Matches[1] } elseif ($env:E2E_LANE) { throw "E2E_LANE phải có dạng 2/3: $($env:E2E_LANE)" } else { 0 }
$webPort, $apiPort = (3100 + $lane), (8765 + $lane)
# Another program may hold the API port (owner, 26/12/2026: 8768): take the next free one ten up. The web port is not moved: held, it is
# most likely an earlier run of this part, which shares its build folder, and the check below stops.
while ($apiPort -lt 8800 -and (netstat.exe -ano -p tcp | Select-String 'LISTENING' | Select-String ":$apiPort\s")) { $apiPort += 10 }
if ($lane) {
    $env:NEXT_DIST_DIR = ".next-e2e-$lane"
    # The seconds of each test, the source of tests/e2e/durations.json (--reporter=line,json).
    $env:PLAYWRIGHT_JSON_OUTPUT_NAME = Join-Path $repo "logs\e2e-lane-$lane.json"
}
$env:APP_ORIGIN = "http://127.0.0.1:$webPort"
$env:PYTHON_API_ORIGIN = "http://127.0.0.1:$apiPort"
$env:E2E_PYTHON_PORT = "$apiPort"
$env:INVESTMENT_E2E_AUTH = '1'
$env:INVESTMENT_E2E_SESSION = [guid]::NewGuid().ToString('N')
$env:E2E_EXTERNAL_SERVERS = '1'

$backend = $null
$frontend = $null
function Wait-Url([string]$Url, [int]$Seconds) {
    $end = (Get-Date).AddSeconds($Seconds)
    do {
        try { Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec 2 | Out-Null; return } catch { Start-Sleep -Milliseconds 250 }
    } while ((Get-Date) -lt $end)
    throw "E2E server did not become ready: $Url"
}
function Stop-E2eListeners {
    $ids = netstat.exe -ano -p tcp | Select-String ":$webPort\s|:$apiPort\s" | ForEach-Object {
        $columns = ($_ -split '\s+') | Where-Object { $_ }
        if ($columns.Count -ge 5 -and $columns[3] -eq 'LISTENING') { $columns[4] }
    } | Sort-Object -Unique
    foreach ($idValue in $ids) {
        if ($idValue -match '^\d+$' -and $idValue -ne '0') {
            Stop-Process -Id ([int]$idValue) -Force -ErrorAction SilentlyContinue
        }
    }
}

$occupied = netstat.exe -ano -p tcp | Select-String 'LISTENING' | Select-String ":$webPort\s|:$apiPort\s"
if ($occupied) { throw "E2E port $webPort or $apiPort is already in use; stop the old test run first." }

try {
    $backend = Start-Process -FilePath $python -ArgumentList @((Join-Path $repo 'tests\e2e\fixture_backend.py')) -WorkingDirectory $repo -WindowStyle Hidden -PassThru
    $frontend = Start-Process -FilePath 'node.exe' -ArgumentList @('node_modules/next/dist/bin/next', 'dev', '--hostname', '127.0.0.1', '--port', "$webPort") `
        -WorkingDirectory $web -WindowStyle Hidden -PassThru
    Wait-Url "http://127.0.0.1:$apiPort/health" 60
    Wait-Url "http://127.0.0.1:$webPort/login" 180
    & $playwright test @PlaywrightArgs
    exit $LASTEXITCODE
} finally {
    Stop-E2eListeners
}
