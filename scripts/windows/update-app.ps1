# Keep the running app on the latest origin/main. Task Scheduler calls this every 10 minutes (register-tasks.ps1).
# Runs only when the working tree is on main with no tracked changes, so work in progress on a branch is never touched.
# New commits, or a build that is not HEAD's (a merge made on this machine, verify.ps1 rebuilt .next): fast-forward, install dependencies whose lock files changed, build the web app, restart API and web.
# A failed build returns to the previous commit and rebuilds it, so the app keeps running the last good version.
. (Join-Path $PSScriptRoot 'common.ps1')
$log = Join-Path $script:RepoRoot 'logs\update.log'
New-Item -ItemType Directory -Force -Path (Split-Path $log) | Out-Null
function Write-Log([string]$message) { "$(Get-Date -Format o) $message" | Add-Content -LiteralPath $log -Encoding UTF8 }
function Invoke-Native([string]$step, [scriptblock]$command) {
    $output = & $command 2>&1 | Out-String
    if ($LASTEXITCODE -ne 0) { Write-Log "$step exit=$LASTEXITCODE"; throw "$step failed" }
}

Set-Location -LiteralPath $script:RepoRoot
# One run at a time (21/12/2026: a hand-started update and the 10-minute task built .next at once, and both builds failed); a run
# that finds the lock taken leaves the work to the next one. A run that dies frees the lock with its process.
$lock = Enter-RepoLock 'UpdateApp'
if (-not $lock) { Write-Log 'skip running'; return }
try {
    & {
        $ErrorActionPreference = 'Continue'  # git writes progress to stderr; exit codes decide
        $branch = (git rev-parse --abbrev-ref HEAD).Trim()
        if ($branch -ne 'main') { Write-Log "skip branch=$branch"; return }
        if (git status --porcelain --untracked-files=no) { Write-Log 'skip tracked-changes'; return }
        $fetch = Invoke-NativeRetry { git fetch --quiet origin main }
        foreach ($failure in $fetch.Failures) { Write-Log "fetch try $failure" }
        if ($fetch.Exit -ne 0) { Write-Log "fetch exit=$($fetch.Exit)"; return }
        $old, $new = (git rev-parse HEAD).Trim(), (git rev-parse origin/main).Trim()
        $web = Join-Path $script:RepoRoot 'apps\web'
        if ($old -eq $new -and (Test-WebDeployed $web $old)) { return }  # nothing new and running HEAD's build: no log line every 10 minutes
        git merge-base --is-ancestor HEAD origin/main
        if ($LASTEXITCODE -ne 0) { Write-Log "skip diverged head=$($old.Substring(0, 7))"; return }

        # 28/12/2026: a merge restarted the app at 20:03, in the middle of the 20:00 run. The next 10-minute run updates once it has ended.
        if (Test-RepoLockHeld 'AfterClose') { Write-Log 'skip after-close'; 'Scheduled run in progress: the app updates within 10 minutes of its end.'; return }

        $changed = @(git diff --name-only $old $new)
        $python = Get-RepoPython
        try {
            Invoke-Native 'merge' { git merge --quiet --ff-only origin/main }
            if ($changed -contains 'backend/requirements.lock') { Invoke-Native 'pip-lock' { & $python -m pip install --quiet -r backend/requirements.lock } }
            if ($changed -contains 'backend/pyproject.toml') { Invoke-Native 'pip-editable' { & $python -m pip install --quiet --no-deps --no-build-isolation -e backend } }
            if ($changed -contains 'apps/web/package-lock.json') { Invoke-Native 'npm-ci' { npm.cmd --prefix $web ci } }
            Invoke-Native 'build' { npm.cmd --prefix $web run build }
            Set-Content -LiteralPath (Join-Path $web '.next\deployed-commit') -Value $new -Encoding ascii
            $result = if ($old -eq $new) { "rebuilt $($new.Substring(0, 7))" } else { "updated $($old.Substring(0, 7))..$($new.Substring(0, 7))" }
        } catch {
            Write-Log "failed $($_.Exception.Message); back to $($old.Substring(0, 7))"
            git reset --quiet --hard $old
            try {
                Invoke-Native 'rebuild-previous' { npm.cmd --prefix $web run build }
                Set-Content -LiteralPath (Join-Path $web '.next\deployed-commit') -Value $old -Encoding ascii
            } catch { Write-Log 'previous build failed too' }
            $result = "kept $($old.Substring(0, 7))"
        }
        git checkout --quiet -- apps/web/next-env.d.ts 2>$null  # the build rewrites it; never committed

        # Restart: stop this repository's API and web processes (stop-app.ps1), then start them again with start-app.ps1.
        & powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'stop-app.ps1') | Out-Null
        Start-Sleep -Seconds 2
        & powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'start-app.ps1') | Out-Null
        $appExit = $LASTEXITCODE
        # The remote MCP for claude.ai (28/11/2026) loads the code once at start, so it restarts with the app.
        $mcp = & powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'restart-mcp-remote.ps1') | Out-String
        $chat = & powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'restart-telegram-chat.ps1') | Out-String
        Write-Log "$result restart exit=$appExit mcp-remote=$($mcp.Trim()) telegram-chat=$($chat.Trim())"
    }
} finally {
    Exit-RepoLock $lock
}
