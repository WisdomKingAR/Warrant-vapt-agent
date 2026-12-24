# Starts the Warrant backend (port 8100) and frontend (port 3100) in this window.
# Other ports: .\start.ps1 -UiPort 4200 -ApiPort 9100
# Ctrl+C or closing the window stops both.
# It also starts ZAP and Juice Shop in Docker. -NoDocker skips that, for the demo only.
param([switch]$NoBrowser, [switch]$NoDocker, [int]$UiPort = 3100, [int]$ApiPort = 8100)

$backend = Join-Path $PSScriptRoot 'backend'
$frontend = Join-Path $PSScriptRoot 'frontend'
$python = Join-Path $backend '.venv\Scripts\python.exe'

if (-not (Test-Path $python)) {
    Write-Host "The backend environment is missing. Run this, then try again:"
    Write-Host "  cd `"$backend`"; python -m venv .venv; .\.venv\Scripts\python.exe -m pip install -r requirements.txt"
    exit 1
}
if (-not (Test-Path (Join-Path $frontend 'node_modules'))) {
    Write-Host "The frontend packages are missing. Run this, then try again:"
    Write-Host "  cd `"$frontend`"; npm install"
    exit 1
}
foreach ($port in $ApiPort, $UiPort) {
    $busy = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($busy) {
        Write-Host "Port $port is already in use by process $($busy.OwningProcess). Please close it, then try again."
        exit 1
    }
}

if (-not $NoDocker) {
    docker info *> $null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Docker is not running. Open Docker Desktop and try again, or use .\start.ps1 -NoDocker for the demo only."
        exit 1
    }
    $compose = @('compose')
    $envFile = Join-Path $backend '.env'
    if (Test-Path $envFile) { $compose += '--env-file', $envFile }
    $compose += '-f', (Join-Path $PSScriptRoot 'lab\docker-compose.yml'), 'up', '-d', 'zap', 'juice-shop', 'lab-https'
    docker @compose
    if ($LASTEXITCODE -ne 0) { Write-Host 'The lab containers did not start. See the messages above.'; exit 1 }
    Write-Host 'ZAP, Juice Shop and its HTTPS copy (https://localhost:3443) are starting. ZAP can take a minute or two to answer.'
}

# Stops a process we started and everything it spawned, by process id.
# The creation time check guards against Windows reusing an old process id.
function Stop-Tree($id, $since) {
    Get-CimInstance Win32_Process -Filter "ParentProcessId=$id" |
        Where-Object { $_.CreationDate -ge $since } |
        ForEach-Object { Stop-Tree $_.ProcessId $_.CreationDate }
    Stop-Process -Id $id -Force -ErrorAction SilentlyContinue
}

function Test-Backend {
    try { (Invoke-WebRequest "http://localhost:$ApiPort/health" -UseBasicParsing -TimeoutSec 5).StatusCode -eq 200 }
    catch { $false }
}

function Test-Frontend {
    $client = New-Object System.Net.Sockets.TcpClient
    try { $client.Connect('localhost', $UiPort); $true }
    catch { $false }
    finally { $client.Close() }
}

# The screen and the backend have to agree on both addresses.
$env:WARRANT_UI_PORT = "$UiPort"
$env:NEXT_PUBLIC_API_URL = "http://127.0.0.1:$ApiPort"
$env:NEXT_PUBLIC_WS_URL = "ws://127.0.0.1:$ApiPort"

$started = @()
try {
    # Same console window, so the backend's human token line is visible here.
    $started += Start-Process $python "-m uvicorn app.main:app --port $ApiPort" -WorkingDirectory $backend -NoNewWindow -PassThru
    $started += Start-Process 'npm.cmd' "run dev -- --port $UiPort" -WorkingDirectory $frontend -NoNewWindow -PassThru

    $deadline = (Get-Date).AddSeconds(120)
    while (-not ((Test-Backend) -and (Test-Frontend))) {
        if ($started | Where-Object { $_.HasExited }) { throw 'A server stopped during startup. See its messages above.' }
        if ((Get-Date) -gt $deadline) { throw 'The servers did not answer within 120 seconds.' }
        Start-Sleep -Seconds 1
    }

    Write-Host "`nWarrant is running at http://localhost:$UiPort . The human token is printed above. Press Ctrl+C to stop."
    if (-not $NoBrowser) { Start-Process "http://localhost:$UiPort" }

    while (-not ($started | Where-Object { $_.HasExited })) { Start-Sleep -Seconds 1 }
    Write-Host 'One of the servers stopped, so the other is being stopped too.'
}
finally {
    foreach ($process in $started) { Stop-Tree $process.Id $process.StartTime }
}
