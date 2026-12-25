# Run every automated check and print one result line per check. Exit 1 when any check fails.
# Synthetic data only; live sources, Telegram and AI are never contacted. The dependency audit asks the public vulnerability
# databases (PyPI/OSV, npm) about package names and versions only.
# Checks that do not depend on each other run side by side, each lane in its own process (owner, 25/12/2026); the browser tests run
# after them, as they slow down under load: three parts side by side, each with its own servers, build folder and store (test-e2e.ps1).
. (Join-Path $PSScriptRoot 'common.ps1')
$python = Get-RepoPython
$web = Join-Path $script:RepoRoot 'apps\web'
# The last verify build's route types would otherwise reach tsc (a page removed since would fail the typecheck).
Remove-Item -LiteralPath (Join-Path $web '.next-verify') -Recurse -Force -ErrorAction SilentlyContinue
# The same for the browser tests' build folders; the rest of them is kept, so their pages compile faster.
1..3 | ForEach-Object { foreach ($types in 'types', 'dev\types') {
    Remove-Item -LiteralPath (Join-Path $web ".next-e2e-$_\$types") -Recurse -Force -ErrorAction SilentlyContinue } }
# The backend tests in parts by folder; the last part is everything else, so a new folder or file is always run.
$parts = [ordered]@{
    'backend pytest (api)'      = @('api')
    'backend pytest (domain)'   = @('domain')
    'backend pytest (market)'   = @('market')
    'backend pytest (services)' = @('services', 'valuation')
}
$checks = [ordered]@{
    'dependency audit' = {
        # Locked Python packages (any known vulnerability) and the web app's runtime packages (high or critical).
        & $python -m pip_audit -r (Join-Path $root 'backend\requirements.lock') --no-deps --disable-pip --progress-spinner off
        $py = $LASTEXITCODE
        npm.cmd --prefix $web audit --omit=dev --audit-level=high
        $global:LASTEXITCODE = [int](($py -ne 0) -or ($LASTEXITCODE -ne 0))
    }
    'web typecheck'   = { npm.cmd --prefix $web run typecheck }
    'web lint'        = { npm.cmd --prefix $web run lint }
    'web unit tests'  = { npm.cmd --prefix $web run test -- --run }
    # Into its own folder: rebuilding .next under the running app broke its pages (26/11/2026).
    'web build'       = { $env:NEXT_DIST_DIR = '.next-verify'; try { npm.cmd --prefix $web run build } finally { Remove-Item Env:NEXT_DIST_DIR } }
    'browser e2e 1/3' = { $env:E2E_LANE = '1/3'; npm.cmd --prefix $web run test:e2e -- '--reporter=line,json' }
    'browser e2e 2/3' = { $env:E2E_LANE = '2/3'; npm.cmd --prefix $web run test:e2e -- '--reporter=line,json' }
    'browser e2e 3/3' = { $env:E2E_LANE = '3/3'; npm.cmd --prefix $web run test:e2e -- '--reporter=line,json' }
}
$tests = Join-Path $script:RepoRoot 'backend\tests'
$pytest = @{}  # no shared cache folder: the parts would write it at once
foreach ($name in $parts.Keys) { $pytest[$name] = @($parts[$name] | ForEach-Object { Join-Path $tests $_ }) }
$pytest['backend pytest (còn lại)'] = @($tests) + @($parts.Values | ForEach-Object { $_ } | ForEach-Object { "--ignore=$(Join-Path $tests $_)" })
# Lanes run at once; the checks of one lane run in order (the build writes route types the typecheck reads).
$lanes = @(
    @('dependency audit'),
    @('web typecheck', 'web build'),
    @('web lint', 'web unit tests')
)
$failed = @()
$runLane = {
    param($names, $texts, $pytest, $python, $web, $root)
    $ErrorActionPreference = 'Continue'  # native tools write progress to stderr; the exit code decides
    Set-Location -LiteralPath $root
    foreach ($name in $names) {
        $started = Get-Date
        $global:LASTEXITCODE = 1  # a check that never ran its command has not passed
        if ($pytest.ContainsKey($name)) {
            $arguments = @($pytest[$name])
            $output = & $python -m pytest @arguments -q -p no:warnings -p no:cacheprovider 2>&1 | Out-String
        } else {
            $output = & ([scriptblock]::Create($texts[$name])) 2>&1 | Out-String
        }
        [pscustomobject]@{ Name = $name; Exit = $LASTEXITCODE; Output = $output; Seconds = [int]((Get-Date) - $started).TotalSeconds }
    }
}
function Start-Lane([string[]]$names) {
    $texts = @{}
    foreach ($name in $names) { if ($checks.Contains($name)) { $texts[$name] = $checks[$name].ToString() } }
    Start-Job -ScriptBlock $runLane -ArgumentList $names, $texts, $pytest, $python, $web, $script:RepoRoot
}
function Write-Result($result) {
    $name, $output = $result.Name, $result.Output
    if ($result.Exit -eq 0) { Write-Host "PASS $name ($($result.Seconds)s)"; return }
    Write-Host "FAIL $name ($($result.Seconds)s)"
    # The whole output goes to logs\verify-<check>.log: the last lines alone hide which test failed and why.
    $logs = Join-Path $script:RepoRoot 'logs'
    New-Item -ItemType Directory -Force -Path $logs | Out-Null
    $file = Join-Path $logs "verify-$(($name -replace '\W+', '-').Trim('-')).log"
    $output | Set-Content -LiteralPath $file -Encoding UTF8
    $lines = $output -split "`n"
    $errors = $lines | Select-String -Pattern '^\s+\d+\) |^FAILED |Error:|Expected|Received' | Select-Object -First 30 | ForEach-Object { $_.Line.TrimEnd() }
    Write-Host ((@($errors) + @('') + @($lines | Select-Object -Last 15)) -join "`n")
    Write-Host "Nhật ký đầy đủ: $file"
    if ($name -like 'browser e2e*') {
        # One line per failing test, kept across runs, to see which tests fail now and then.
        $lines | Select-String -Pattern '^\s+\[\w+\] .+\.spec\.ts:\d+:\d+' | ForEach-Object { "$(Get-Date -Format o) $($_.Line.Trim())" } |
            Add-Content -LiteralPath (Join-Path $logs 'e2e-failures.log') -Encoding UTF8
    }
    $script:failed += $name
}
$ErrorActionPreference = 'Continue'
Push-Location $script:RepoRoot
try {
    foreach ($batch in @('checks', 'browser')) {
        $expected = if ($batch -eq 'browser') { @(1..3 | ForEach-Object { , @("browser e2e $_/3") }) } else { @($pytest.Keys | ForEach-Object { , @($_) }) + $lanes }
        $waiting = @{}
        foreach ($lane in $expected) { $waiting[(Start-Lane $lane).Id] = $lane }
        while ($waiting.Count) {
            $job = Wait-Job -Id @($waiting.Keys) -Any
            $results = @(Receive-Job -Job $job -ErrorAction SilentlyContinue | Where-Object { $_.Name })
            foreach ($name in $waiting[$job.Id]) {
                $result = $results | Where-Object { $_.Name -eq $name } | Select-Object -First 1
                if (-not $result) { $result = [pscustomobject]@{ Name = $name; Exit = 1; Output = 'Tiến trình kiểm tra dừng trước khi có kết quả.'; Seconds = 0 } }
                Write-Result $result
            }
            $waiting.Remove($job.Id)
            Remove-Job -Job $job -Force
        }
    }
} finally {
    # The build and the browser tests' dev server rewrite next-env.d.ts; it is never committed, so it is put back.
    git -C $script:RepoRoot checkout --quiet -- apps/web/next-env.d.ts 2>$null
    Pop-Location
}
if ($failed) { Write-Host "Không đạt: $($failed -join ', ')"; exit 1 }
Write-Host 'Tất cả kiểm tra tự động đã đạt (dữ liệu tổng hợp; kiểm chứng live chưa chạy).'
