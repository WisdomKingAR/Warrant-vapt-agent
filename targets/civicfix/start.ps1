# Runs CivicFix on this machine against a local database, so it can be scanned.
#   .\targets\civicfix\start.ps1 -Path "C:\path\to\CivicFix"          normal use
#   .\targets\civicfix\start.ps1 -Path "C:\path\to\CivicFix" -Scan    before a scan
# -Scan replaces the Cloudinary and Gemini keys with fake ones, so a scanner
# cannot fill the image store or spend the model quota. -Setup installs packages,
# builds the database and adds demo data.
param([string]$Path = $env:CIVICFIX_DIR, [switch]$Scan, [switch]$Setup)
$ErrorActionPreference = 'Stop'

if (-not $Path -or -not (Test-Path (Join-Path $Path 'backend\prisma'))) {
    Write-Host 'Give the CivicFix folder with -Path, or set CIVICFIX_DIR.'
    exit 1
}
$backend = Join-Path $Path 'backend'
$frontend = Join-Path $Path 'frontend'

docker compose -f (Join-Path $PSScriptRoot 'docker-compose.yml') up -d --wait
if ($LASTEXITCODE -ne 0) { Write-Host 'The local database did not start. Is Docker Desktop open?'; exit 1 }

# A variable set here wins over CivicFix's own .env file.
$local = 'postgresql://postgres:postgres@127.0.0.1:5433/civicfix'
$env:DATABASE_URL = $local
$env:DIRECT_URL = $local
$env:NODE_ENV = 'development'
$env:PORT = '4000'
$env:FRONTEND_URL = 'http://localhost:3000'
$env:CORS_ORIGINS = 'http://localhost:3000'
$env:VITE_API_BASE_URL = 'http://localhost:4000'
$env:SUPABASE_URL = 'http://127.0.0.1:9'
$env:SUPABASE_ANON_KEY = 'unused'
$env:SUPABASE_SERVICE_ROLE_KEY = 'unused'
if ($Scan) {
    $env:GEMINI_API_KEY = 'fake-key-for-scanning'
    $env:CLOUDINARY_CLOUD_NAME = 'fake-cloud-for-scanning'
    $env:CLOUDINARY_API_KEY = 'fake-key-for-scanning'
    $env:CLOUDINARY_API_SECRET = 'fake-secret-for-scanning'
    Write-Host 'Scan mode: image uploads and AI checks will fail on purpose.'
}

if ($Setup) {
    foreach ($folder in $backend, $frontend) {
        Push-Location $folder
        npm ci --no-audit --no-fund
        if ($LASTEXITCODE -ne 0) { Pop-Location; exit 1 }
        Pop-Location
    }
    Push-Location $backend
    npx prisma generate; if ($LASTEXITCODE -ne 0) { Pop-Location; exit 1 }
    npx prisma migrate deploy; if ($LASTEXITCODE -ne 0) { Pop-Location; exit 1 }
    npm run prisma:seed; if ($LASTEXITCODE -ne 0) { Pop-Location; exit 1 }
    Pop-Location
}

function Stop-Tree($id, $since) {
    Get-CimInstance Win32_Process -Filter "ParentProcessId=$id" |
        Where-Object { $_.CreationDate -ge $since } |
        ForEach-Object { Stop-Tree $_.ProcessId $_.CreationDate }
    Stop-Process -Id $id -Force -ErrorAction SilentlyContinue
}

$started = @()
try {
    $started += Start-Process 'npm.cmd' 'run dev' -WorkingDirectory $backend -NoNewWindow -PassThru
    $started += Start-Process 'npm.cmd' 'run dev -- --host 127.0.0.1' -WorkingDirectory $frontend -NoNewWindow -PassThru
    Write-Host "`nCivicFix: screen http://localhost:3000 , API http://localhost:4000 . Press Ctrl+C to stop."
    while (-not ($started | Where-Object { $_.HasExited })) { Start-Sleep -Seconds 1 }
}
finally {
    foreach ($process in $started) { Stop-Tree $process.Id $process.StartTime }
}
