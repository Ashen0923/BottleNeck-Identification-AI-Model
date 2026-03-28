# PowerShell script to start the Line Balancing Web App
Write-Host "Starting Line Balancing Web App..." -ForegroundColor Green
Write-Host ""
Set-Location $PSScriptRoot
python app.py



