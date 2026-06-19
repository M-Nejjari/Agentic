# PowerShell Startup script for Windows
# Systeme Multi-Agents Medical - Orientation Clinique Preliminaire

Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host "   Systeme Multi-Agents Medical - Orientation Clinique" -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan

# Create .env from .env.example if missing
if (-not (Test-Path ".env")) {
    Write-Host "Creating .env from .env.example..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
}

# 1. Start FastMCP Server
Write-Host "1/3 Launching FastMCP Server on port 8001..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "python mcp_server/server.py" -WindowStyle Normal

# Wait for MCP server setup
Start-Sleep -Seconds 2

# 2. Start FastAPI Backend
Write-Host "2/3 Launching FastAPI Backend on port 8000..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd backend; uvicorn app.api:app --host 0.0.0.0 --port 8000 --reload" -WindowStyle Normal

# Wait for API setup
Start-Sleep -Seconds 2

# 3. Start Streamlit Frontend
Write-Host "3/3 Launching Streamlit Frontend on port 8501..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "streamlit run frontend/app.py" -WindowStyle Normal

Write-Host "All processes have been started in separate terminal windows." -ForegroundColor Yellow
Write-Host "Close the spawned PowerShell windows to stop the services." -ForegroundColor Yellow
