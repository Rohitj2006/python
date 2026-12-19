$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$logPath = Join-Path $repoRoot 'autosave.log'
Set-Location -LiteralPath $repoRoot

$status = git status --porcelain
if ($LASTEXITCODE -ne 0) {
    throw "Unable to inspect the local repository."
}

if ($status) {
    git add --all
    if ($LASTEXITCODE -ne 0) {
        throw "Unable to stage autosave changes."
    }

    git commit --message "Autosave: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
    if ($LASTEXITCODE -ne 0) {
        throw "Unable to create a local autosave commit."
    }
}

try {
    $previousErrorPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $pushOutput = git push origin main 2>&1
    $pushExitCode = $LASTEXITCODE
}
finally {
    $ErrorActionPreference = $previousErrorPreference
}

if ($pushExitCode -ne 0) {
    $timestamp = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
    $message = "$timestamp - GitHub push failed; local changes remain saved. $($pushOutput -join ' ')"
    Add-Content -LiteralPath $logPath -Value $message
    Write-Warning "GitHub is unavailable. Local changes were committed and will be pushed on the next scheduled run."
    exit 0
}
