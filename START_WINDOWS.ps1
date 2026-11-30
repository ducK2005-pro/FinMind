# FinMind Lab 4.0 - PowerShell Launcher
$Host.UI.RawUI.WindowTitle = "FinMind Lab 4.0 - Windows Launcher"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "        FINMIND LAB 4.0 - RESEARCH STUDIO (WINDOWS)" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host ""

$PythonExe = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $PythonExe)) {
    Write-Host "[LOI] Khong tim thay $PythonExe!" -ForegroundColor Red
    Read-Host "Nhan Enter de thoat..."
    exit 1
}

# 1. Khoi dong Hardhat Node
Write-Host "[1/3] Dang khoi dong Hardhat Local Node (Port 8545)..." -ForegroundColor Yellow
$HardhatDir = Join-Path $Root "hardhat"
Start-Process cmd.exe -ArgumentList "/k title Hardhat Node (8545) & cd /d `"$HardhatDir`" & npm run chain"

# 2. Cho Hardhat Node san sang
Write-Host "Dang cho mang Hardhat san sang (5 giay)..." -ForegroundColor Gray
Start-Sleep -Seconds 5

# 3. Deploy smart contracts
Write-Host ""
Write-Host "[2/3] Dang deploy Smart Contracts len Hardhat Local..." -ForegroundColor Yellow
Set-Location $HardhatDir
npm run deploy
Set-Location $Root

# 4. Khoi chay Streamlit
Write-Host ""
Write-Host "[3/3] Dang khoi chay Streamlit Web Dashboard..." -ForegroundColor Green
Write-Host "Trinh duyet se tu dong mo tai: http://localhost:8501" -ForegroundColor Green
Write-Host "(Nhan Ctrl + C de dung web)" -ForegroundColor Gray
Write-Host ""

& $PythonExe -m streamlit run app.py
