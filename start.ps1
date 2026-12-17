$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

$VenvPython = "$ProjectRoot\.venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Error "Virtual environment not found. Run .\setup.ps1 first."
    exit 1
}

function Find-FreePort([int]$StartPort) {
    $port = $StartPort
    while ($true) {
        $inUse = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
        if (-not $inUse) { return $port }
        $port++
    }
}

$DesiredBackend = 8000
$DesiredFrontend = 5173
if (Test-Path "$ProjectRoot\.env") {
    Get-Content "$ProjectRoot\.env" | ForEach-Object {
        if ($_ -match "^BACKEND_PORT=(\d+)") { $DesiredBackend = [int]$matches[1] }
        if ($_ -match "^FRONTEND_PORT=(\d+)") { $DesiredFrontend = [int]$matches[1] }
    }
}

$BackendPort = Find-FreePort $DesiredBackend
$FrontendPort = Find-FreePort $DesiredFrontend

if ($BackendPort -ne $DesiredBackend) {
    Write-Host "Port $DesiredBackend is already in use; using free backend port $BackendPort instead." -ForegroundColor Yellow
}
if ($FrontendPort -ne $DesiredFrontend) {
    Write-Host "Port $DesiredFrontend is already in use; using free frontend port $FrontendPort instead." -ForegroundColor Yellow
}

$env:BACKEND_PORT = "$BackendPort"
$env:FRONTEND_PORT = "$FrontendPort"

Write-Host "Starting PocketProof Backend (http://127.0.0.1:$BackendPort)..." -ForegroundColor Cyan
$BackendProc = Start-Process -FilePath $VenvPython `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "$BackendPort" `
    -WorkingDirectory "$ProjectRoot\backend" -PassThru

Write-Host "Starting PocketProof Frontend (http://127.0.0.1:$FrontendPort)..." -ForegroundColor Cyan
$FrontendProc = Start-Process -FilePath "npm.cmd" `
    -ArgumentList "run", "dev" `
    -WorkingDirectory "$ProjectRoot\frontend" -PassThru

Write-Host ""
Write-Host "===============================================" -ForegroundColor Green
Write-Host " PocketProof is running!" -ForegroundColor Green
Write-Host " Frontend UI : http://127.0.0.1:$FrontendPort"
Write-Host " Backend API : http://127.0.0.1:$BackendPort"
Write-Host " Swagger Docs: http://127.0.0.1:$BackendPort/docs"
Write-Host "===============================================" -ForegroundColor Green
Write-Host "Press Ctrl+C to stop both services."

try {
    Wait-Process -Id $BackendProc.Id, $FrontendProc.Id
} finally {
    if (-not $BackendProc.HasExited) { Stop-Process -Id $BackendProc.Id -Force -ErrorAction SilentlyContinue }
    if (-not $FrontendProc.HasExited) { Stop-Process -Id $FrontendProc.Id -Force -ErrorAction SilentlyContinue }
}
