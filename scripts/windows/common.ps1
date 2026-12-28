# Shared helpers: absolute repository paths and .env.local loading without printing values.
$ErrorActionPreference = 'Stop'
$script:RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path

function Import-LocalEnv {
    $rootFile = Join-Path $script:RepoRoot '.env.local'
    $webFile = Join-Path $script:RepoRoot 'apps\web\.env.local'
    $file = if (Test-Path -LiteralPath $rootFile) { $rootFile } elseif (Test-Path -LiteralPath $webFile) { $webFile } else { $rootFile }
    if (-not (Test-Path -LiteralPath $file)) { throw "Thiếu .env.local ở thư mục gốc hoặc apps\web (tạo từ .env.example; không đưa vào Git)." }
    foreach ($line in Get-Content -LiteralPath $file -Encoding UTF8) {
        if ($line -match '^\s*#' -or $line -notmatch '^\s*([A-Z0-9_]+)\s*=\s*(.*)$') { continue }
        $value = $Matches[2].Trim()
        if ($value.Length -ge 2 -and $value.StartsWith('"') -and $value.EndsWith('"')) { $value = $value.Substring(1, $value.Length - 2) }
        [Environment]::SetEnvironmentVariable($Matches[1], $value, 'Process')
    }
}

# update-app.ps1 writes the commit it built and restarted into .next\deployed-commit. Any other build (verify.ps1, a manual one)
# replaces .next and so drops the marker, and a merge made on this machine moves HEAD past it: either way the running app is not
# HEAD's code and must be rebuilt and restarted (26/11/2026).
function Test-WebDeployed([string]$webDir, [string]$head) {
    $marker = Join-Path $webDir '.next\deployed-commit'
    if (-not (Test-Path -LiteralPath $marker)) { return $false }
    return (Get-Content -LiteralPath $marker -TotalCount 1).Trim() -eq $head
}

# A native command tried twice, $Wait seconds apart; Failures keeps each failed try's exit code and the command's last line, so the
# log says why (21/12/2026: update-app's fetch failed with exit 128 five times since November, always fine on the next run, and the
# reason had been thrown away).
function Invoke-NativeRetry([scriptblock]$Command, [int]$Wait = 15, [int]$Tries = 2) {
    $failures = @()
    $code = 0
    for ($try = 1; $try -le $Tries; $try++) {
        $out = @(& $Command 2>&1 | ForEach-Object { "$_".Trim() } | Where-Object { $_ })
        $code = $LASTEXITCODE
        if ($code -eq 0) { break }
        $failures += "exit=$code $(if ($out) { $out[-1] } else { '(no output)' })"
        if ($try -lt $Tries) { Start-Sleep -Seconds $Wait }
    }
    return [pscustomobject]@{ Exit = $code; Failures = $failures }
}

# A lock named for this machine, so two runs of a step never overlap (update-app, 21/12/2026). Returns the held lock, or $null when another
# process holds it; a process that dies holding it frees it (Windows marks the mutex abandoned and the next caller gets it).
function Enter-RepoLock([string]$Name, [int]$Tries = 1) {
    $mutex = New-Object System.Threading.Mutex($false, "Global\InvestmentAgent-$Name")
    try { $got = $mutex.WaitOne(($Tries - 1) * 200) } catch [System.Threading.AbandonedMutexException] { $got = $true }
    if ($got) { return $mutex }
    $mutex.Dispose()
    return $null
}

function Exit-RepoLock($Lock) {
    if ($Lock) { $Lock.ReleaseMutex(); $Lock.Dispose() }
}

# Whether another process holds the lock; looking takes it for an instant, so a run that must have it waits a little (-Tries).
function Test-RepoLockHeld([string]$Name) {
    $lock = Enter-RepoLock $Name
    Exit-RepoLock $lock
    return $null -eq $lock
}

function Get-RepoPython {
    $python = Join-Path $script:RepoRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $python)) { throw "Thiếu môi trường Python tại $python (chạy scripts\windows\doctor.ps1)." }
    return $python
}
