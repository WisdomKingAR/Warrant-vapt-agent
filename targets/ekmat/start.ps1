# Runs Ekmat on this machine so it can be scanned.
#   .\targets\ekmat\start.ps1 -Path "C:\path\to\Ekmat"          add -Setup the first time
#   .\targets\ekmat\start.ps1 -Path "C:\path\to\Ekmat" -Scan    before a scan
# -Scan hides the event API key, so a scanner cannot spend it.
param([string]$Path = $env:EKMAT_DIR, [switch]$Scan, [switch]$Setup)
$ErrorActionPreference = 'Stop'

if (-not $Path -or -not (Test-Path (Join-Path $Path 'backend\deploy\index'))) {
    Write-Host 'Give the Ekmat folder with -Path, or set EKMAT_DIR.'
    exit 1
}
$backend = Join-Path $Path 'backend'
$frontend = Join-Path $Path 'frontend'
$python = Join-Path $backend '.venv\Scripts\python.exe'

if ($Setup) {
    if (-not (Test-Path $python)) { py -3.13 -m venv (Join-Path $backend '.venv') }
    & $python -m pip install -q -r (Join-Path $backend 'requirements.txt')
    if ($LASTEXITCODE -ne 0) { exit 1 }
    Push-Location $frontend
    npm ci --no-audit --no-fund
    Pop-Location
    if ($LASTEXITCODE -ne 0) { exit 1 }
}
if (-not (Test-Path $python)) { Write-Host 'Run this once with -Setup.'; exit 1 }

$env:DATA_DIR = 'deploy/index'
if ($Scan) {
    $env:EVENT_API_KEY = 'fake-key-for-scanning'
    $env:EVENT_API_URL = 'http://127.0.0.1:9'
    Write-Host 'Scan mode: live search will fail on purpose.'
}

function Stop-Tree($id, $since) {
    Get-CimInstance Win32_Process -Filter "ParentProcessId=$id" |
        Where-Object { $_.CreationDate -ge $since } |
        ForEach-Object { Stop-Tree $_.ProcessId $_.CreationDate }
    Stop-Process -Id $id -Force -ErrorAction SilentlyContinue
}

$started = @()
try {
    $started += Start-Process $python '-m uvicorn app.main:create_app --factory --port 8000' -WorkingDirectory $backend -NoNewWindow -PassThru
    $started += Start-Process 'npm.cmd' 'run dev -- --host 127.0.0.1' -WorkingDirectory $frontend -NoNewWindow -PassThru
    Write-Host "`nEkmat: screen http://localhost:5173 , API http://localhost:8000 . Press Ctrl+C to stop."
    while (-not ($started | Where-Object { $_.HasExited })) { Start-Sleep -Seconds 1 }
}
finally {
    foreach ($process in $started) { Stop-Tree $process.Id $process.StartTime }
}
