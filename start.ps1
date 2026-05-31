# AI PR Review - One-Click Start
# Starts backend (FastAPI) and frontend (Vite) concurrently.
# Run once: python -m venv .venv && .venv\Scripts\pip install -r backend\requirements.txt
# Run once: cd frontend && npm install

$ROOT = Split-Path -Parent $MyInvocation.MyCommand.Path
$BACKEND = Join-Path $ROOT "backend"
$FRONTEND = Join-Path $ROOT "frontend"
$VENV = Join-Path $ROOT ".venv"
$pyBin = Join-Path $VENV "Scripts\python.exe"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  AI PR Review" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# ---- Check prerequisites ----
if (-not (Test-Path $VENV)) {
    Write-Host "[ERROR] .venv not found. Run this first:" -ForegroundColor Red
    Write-Host "  cd `"$ROOT`"" -ForegroundColor Yellow
    Write-Host "  python -m venv .venv" -ForegroundColor Yellow
    Write-Host "  .venv\Scripts\pip install -r backend\requirements.txt" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"; exit 1
}
if (-not (Test-Path $pyBin)) {
    Write-Host "[ERROR] venv python not found at $pyBin" -ForegroundColor Red
    Read-Host "Press Enter to exit"; exit 1
}
if (-not (Test-Path "$FRONTEND\node_modules")) {
    Write-Host "[ERROR] node_modules not found. Run:" -ForegroundColor Red
    Write-Host "  cd `"$FRONTEND`" && npm install" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"; exit 1
}

Write-Host "[OK] Venv       : $VENV" -ForegroundColor Green
Write-Host "[OK] Python     : $pyBin" -ForegroundColor Green
Write-Host "[OK] Frontend   : $FRONTEND" -ForegroundColor Green

# ---- Free ports ----
foreach ($port in @(8000, 3000)) {
    $conn = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($conn) {
        Write-Host "[INFO] Freeing port $port ..." -ForegroundColor Yellow
        Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue
        Start-Sleep -Milliseconds 500
    }
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Backend  : http://127.0.0.1:8000" -ForegroundColor White
Write-Host "  Frontend : http://localhost:3000" -ForegroundColor White
Write-Host "  Ctrl+C to stop" -ForegroundColor Yellow
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# ---- Start backend ----
$backendJob = Start-Job -Name "ai-pr-backend" -ScriptBlock {
    param($pyBin, $dir)
    Set-Location $dir
    & $pyBin -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload 2>&1
} -ArgumentList $pyBin, $BACKEND

# ---- Start frontend ----
$frontendJob = Start-Job -Name "ai-pr-frontend" -ScriptBlock {
    param($dir)
    Set-Location $dir
    & npx vite --host --port 3000 2>&1
} -ArgumentList $FRONTEND

# ---- Monitor ----
$timer = [System.Diagnostics.Stopwatch]::StartNew()
$browserOpened = $false

try {
    while ($true) {
        $bState = $backendJob.State
        $fState = $frontendJob.State

        if ($bState -eq "Failed") {
            Write-Host "[BACKEND FAILED]" -ForegroundColor Red
            Receive-Job $backendJob 2>&1 | ForEach-Object { Write-Host $_ -ForegroundColor Red }
            break
        }
        if ($fState -eq "Failed") {
            Write-Host "[FRONTEND FAILED]" -ForegroundColor Red
            Receive-Job $frontendJob 2>&1 | ForEach-Object { Write-Host $_ -ForegroundColor Red }
            break
        }
        if ($bState -eq "Completed" -and $fState -eq "Completed") { break }

        Start-Sleep -Milliseconds 500

        if (-not $browserOpened -and $timer.Elapsed.TotalSeconds -gt 3) {
            Start-Process "http://localhost:3000" -ErrorAction SilentlyContinue
            $browserOpened = $true
        }
    }
} finally {
    Write-Host "`nShutting down..." -ForegroundColor Yellow
    Stop-Job -Name "ai-pr-backend", "ai-pr-frontend" -ErrorAction SilentlyContinue
    Remove-Job -Name "ai-pr-backend", "ai-pr-frontend" -Force -ErrorAction SilentlyContinue
    foreach ($port in @(8000, 3000)) {
        $r = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
        if ($r) { Stop-Process -Id $r.OwningProcess -Force -ErrorAction SilentlyContinue }
    }
    Write-Host "All services stopped." -ForegroundColor Green
}
