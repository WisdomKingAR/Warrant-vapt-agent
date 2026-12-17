# Starts the Warrant backend (port 8000) and frontend (port 3000) in this window.
# Ctrl+C or closing the window stops both.
param([switch]$NoBrowser)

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
foreach ($port in 8000, 3000) {
    $busy = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($busy) {
        Write-Host "Port $port is already in use by process $($busy.OwningProcess). Please close it, then try again."
        exit 1
    }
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
    try { (Invoke-WebRequest 'http://localhost:8000/health' -UseBasicParsing -TimeoutSec 5).StatusCode -eq 200 }
    catch { $false }
}

function Test-Frontend {
    $client = New-Object System.Net.Sockets.TcpClient
    try { $client.Connect('localhost', 3000); $true }
    catch { $false }
    finally { $client.Close() }
}

$started = @()
try {
    # Same console window, so the backend's human token line is visible here.
    $started += Start-Process $python '-m uvicorn app.main:app --port 8000' -WorkingDirectory $backend -NoNewWindow -PassThru
    $started += Start-Process 'npm.cmd' 'run dev' -WorkingDirectory $frontend -NoNewWindow -PassThru

    $deadline = (Get-Date).AddSeconds(120)
    while (-not ((Test-Backend) -and (Test-Frontend))) {
        if ($started | Where-Object { $_.HasExited }) { throw 'A server stopped during startup. See its messages above.' }
        if ((Get-Date) -gt $deadline) { throw 'The servers did not answer within 120 seconds.' }
        Start-Sleep -Seconds 1
    }

    Write-Host "`nWarrant is running at http://localhost:3000 . The human token is printed above. Press Ctrl+C to stop."
    if (-not $NoBrowser) { Start-Process 'http://localhost:3000' }

    while (-not ($started | Where-Object { $_.HasExited })) { Start-Sleep -Seconds 1 }
    Write-Host 'One of the servers stopped, so the other is being stopped too.'
}
finally {
    foreach ($process in $started) { Stop-Tree $process.Id $process.StartTime }
}
