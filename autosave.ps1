param([switch]$Loop)

$ErrorActionPreference = "Continue"
$env:GIT_TERMINAL_PROMPT = "0"
$env:GCM_INTERACTIVE = "never"

$scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$gitCmd = (Get-Command git.exe -ErrorAction SilentlyContinue).Source
if (-not $gitCmd) {
    $gitCmd = "C:\Program Files\Git\cmd\git.exe"
}
if (-not (Test-Path -LiteralPath $gitCmd)) {
    exit 1
}

$repo = (& $gitCmd -C $scriptRoot rev-parse --show-toplevel 2>$null).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($repo)) {
    exit 1
}

Set-Location -LiteralPath $repo
$gitDir = (& $gitCmd rev-parse --git-dir 2>$null).Trim()
if (-not [System.IO.Path]::IsPathRooted($gitDir)) {
    $gitDir = Join-Path $repo $gitDir
}
$logFile = Join-Path $gitDir "auto-save.log"
$indexLock = Join-Path $gitDir "index.lock"

function Write-Log {
    param([string]$Message)
    try {
        if ((Test-Path -LiteralPath $logFile) -and (Get-Item -LiteralPath $logFile).Length -gt 262144) {
            $tail = Get-Content -LiteralPath $logFile -Tail 200
            Set-Content -LiteralPath $logFile -Value $tail
        }
        $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
        Add-Content -LiteralPath $logFile -Value "[$timestamp] $Message"
    }
    catch {
        # Ignore logging errors to stay completely silent.
    }
}

while ($true) {
    try {
        if (Test-Path -LiteralPath $indexLock) {
            Write-Log "SKIP: index.lock exists."
        }
        else {
            $out = & $gitCmd add --all 2>&1
            if ($LASTEXITCODE -ne 0) {
                throw "git add failed: $($out -join ' ')"
            }

            & $gitCmd diff --cached --quiet 2>$null
            $hasStaged = ($LASTEXITCODE -eq 1)

            if ($hasStaged) {
                $stamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
                $out = & $gitCmd commit -q -m "Autosave: $stamp" 2>&1
                if ($LASTEXITCODE -ne 0) {
                    throw "git commit failed: $($out -join ' ')"
                }
                Write-Log "Committed local changes."
            }

            $branch = (& $gitCmd rev-parse --abbrev-ref HEAD 2>$null).Trim()
            if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($branch) -or $branch -eq "HEAD") {
                $branch = "main"
            }

            $out = & $gitCmd fetch -q origin $branch 2>&1
            if ($LASTEXITCODE -ne 0) {
                throw "git fetch failed: $($out -join ' ')"
            }

            $hasRemoteBranch = $false
            & $gitCmd rev-parse --verify "refs/remotes/origin/$branch" *> $null
            if ($LASTEXITCODE -eq 0) {
                $hasRemoteBranch = $true
            }

            if ($hasRemoteBranch) {
                $behind = [int]((& $gitCmd rev-list --count "HEAD..origin/$branch" 2>$null).Trim())
                if ($behind -gt 0) {
                    $out = & $gitCmd pull -q --rebase origin $branch 2>&1
                    if ($LASTEXITCODE -ne 0) {
                        & $gitCmd rebase --abort *> $null
                        throw "git pull --rebase failed (reverted): $($out -join ' ')"
                    }
                    Write-Log "Pulled $behind remote commit(s)."
                }

                $ahead = [int]((& $gitCmd rev-list --count "origin/$branch..HEAD" 2>$null).Trim())
                if ($ahead -gt 0) {
                    $out = & $gitCmd push -q -u origin $branch 2>&1
                    if ($LASTEXITCODE -ne 0) {
                        throw "git push failed: $($out -join ' ')"
                    }
                    Write-Log "Pushed $ahead commit(s) to origin/$branch."
                }
            }
            else {
                $out = & $gitCmd push -q -u origin $branch 2>&1
                if ($LASTEXITCODE -ne 0) {
                    throw "git push failed (initial): $($out -join ' ')"
                }
                Write-Log "Initial push to origin/$branch completed."
            }
        }
    }
    catch {
        Write-Log "ERROR: $($_.Exception.Message)"
        if (-not $Loop) {
            break
        }
    }

    if (-not $Loop) {
        break
    }

    Start-Sleep -Seconds 60
}
