# Start the AWS CDK lessons on Windows (PowerShell).
#   .\start.ps1 --profile my-sandbox --region eu-west-2
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

foreach ($tool in "node", "npm", "uv") {
  if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) {
    Write-Error "Missing $tool. See README.md, 'Before you start'."
  }
}
if (-not (Test-Path node_modules) -or ((Get-Item package-lock.json).LastWriteTime -gt (Get-Item node_modules/.package-lock.json).LastWriteTime)) {
  npm ci --no-audit --no-fund
}
uv sync --frozen --quiet
uv run --frozen labs @args
