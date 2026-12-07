Write-Host "Starting Smart Meter Watchdog API (http://127.0.0.1:8000) and UI (http://localhost:3000)..."
Start-Process python -ArgumentList "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000" -WorkingDirectory $PSScriptRoot
Start-Process npm -ArgumentList "run", "dev" -WorkingDirectory (Join-Path $PSScriptRoot "frontend")
