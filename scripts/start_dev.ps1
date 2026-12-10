# ============================================================
# EKIS Development Startup Script (Windows PowerShell)
# Starts MySQL (if not running), backend, and frontend
# ============================================================

$ROOT = "C:\Projects\ekis"
$VENV = "$ROOT\venv\Scripts"

Write-Host "=== EKIS Development Environment ===" -ForegroundColor Cyan

# Start MySQL if not running
$mysqld = Get-Process -Name "mysqld" -ErrorAction SilentlyContinue
if (-not $mysqld) {
    Write-Host "Starting MySQL..." -ForegroundColor Yellow
    Start-Process -FilePath "C:\xampp\mysql_start.bat" -WindowStyle Hidden
    Start-Sleep -Seconds 5
    Write-Host "MySQL started." -ForegroundColor Green
} else {
    Write-Host "MySQL already running." -ForegroundColor Green
}

# Start backend
Write-Host "Starting FastAPI backend on http://localhost:8000..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", `
    "Set-Location '$ROOT\backend'; & '$VENV\python.exe' -m uvicorn app.main:app --reload"

Start-Sleep -Seconds 4

# Start frontend
Write-Host "Starting Streamlit frontend on http://localhost:8501..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", `
    "Set-Location '$ROOT\frontend'; & '$VENV\streamlit.exe' run app.py"

Write-Host ""
Write-Host "=== EKIS is starting up ===" -ForegroundColor Cyan
Write-Host "  Backend API:  http://localhost:8000" -ForegroundColor White
Write-Host "  API Docs:     http://localhost:8000/api/docs" -ForegroundColor White
Write-Host "  Frontend:     http://localhost:8501" -ForegroundColor White
Write-Host ""
Write-Host "Press Ctrl+C in each terminal to stop." -ForegroundColor Gray
