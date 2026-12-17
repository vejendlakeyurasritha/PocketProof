$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

Write-Host "=== PocketProof Setup (Windows) ===" -ForegroundColor Cyan

# 1. Verify Python
$PythonExe = "python"
if (Get-Command "C:\Users\Deepak Gowda\AppData\Local\Programs\Python\Python313\python.exe" -ErrorAction SilentlyContinue) {
    $PythonExe = "C:\Users\Deepak Gowda\AppData\Local\Programs\Python\Python313\python.exe"
}
& $PythonExe --version

# 2. Verify Node.js
node --version
npm --version

# 3. Create Python venv
if (-not (Test-Path "$ProjectRoot\.venv")) {
    Write-Host "Creating Python virtual environment..."
    & $PythonExe -m venv "$ProjectRoot\.venv"
}

$VenvPython = "$ProjectRoot\.venv\Scripts\python.exe"
& $VenvPython -m pip install --upgrade pip
& $VenvPython -m pip install -r "$ProjectRoot\backend\requirements.txt"

# 4. Install frontend dependencies
Set-Location "$ProjectRoot\frontend"
npm install
Set-Location $ProjectRoot

# 5. Copy .env.example if .env does not exist
if (-not (Test-Path "$ProjectRoot\.env")) {
    Copy-Item "$ProjectRoot\.env.example" "$ProjectRoot\.env"
    Write-Host "Created .env from .env.example — please add your BharatGen Param 2 credentials." -ForegroundColor Yellow
}

# 6. Generate synthetic demonstration documents and seed SQLite
& $VenvPython "$ProjectRoot\scripts\generate_demo_documents.py"
& $VenvPython "$ProjectRoot\scripts\seed_database.py"

# 7. Check Param 2 connection
& $VenvPython "$ProjectRoot\scripts\test_connection.py"

Write-Host "Setup complete. Run .\start.ps1 to launch PocketProof." -ForegroundColor Green
