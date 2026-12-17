$ErrorActionPreference = "Stop"

Set-Location -LiteralPath 'E:\python'

if (-not (git status --porcelain)) {
    exit 0
}

git add --all
git commit --message "Autosave: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
git push origin main
