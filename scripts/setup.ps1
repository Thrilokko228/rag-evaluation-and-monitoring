<#
.SYNOPSIS
    Setup the RAG Evaluation and Monitoring project.
.DESCRIPTION
    Creates the Python virtual environment and installs dependencies.
    Run once before starting the application.
#>
$ErrorActionPreference = "Stop"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$projectDir = Resolve-Path (Join-Path $scriptDir "..")
$venvDir = Join-Path $projectDir ".venv"
$python = "python"

Write-Host "=== RAG Evaluation and Monitoring - Setup ===" -ForegroundColor Cyan
Write-Host "Project directory: $projectDir" -ForegroundColor Gray

# Check Python
Write-Host "`n[1/4] Checking Python..." -ForegroundColor Cyan
if (-not (Get-Command $python -ErrorAction SilentlyContinue)) {
    Write-Error "Python not found on PATH. Install Python 3.11 or 3.12."
}
$pyVersion = & $python --version 2>&1
Write-Host "Found: $pyVersion" -ForegroundColor Green

# Create venv
Write-Host "`n[2/4] Creating virtual environment..." -ForegroundColor Cyan
if (-not (Test-Path $venvDir)) {
    & $python -m venv $venvDir
    Write-Host "Virtual environment created at $venvDir" -ForegroundColor Green
} else {
    Write-Host "Virtual environment already exists." -ForegroundColor Gray
}

$pip = Join-Path $venvDir "Scripts\pip.exe"

# Upgrade pip
Write-Host "`n[3/4] Upgrading pip..." -ForegroundColor Cyan
& $pip install --upgrade pip | Out-Null
Write-Host "pip upgraded." -ForegroundColor Green

# Install dependencies
Write-Host "`n[4/4] Installing dependencies..." -ForegroundColor Cyan
$req = Join-Path $projectDir "requirements.txt"
if (Test-Path $req) {
    & $pip install -r $req
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Dependency installation failed."
    }
    Write-Host "Dependencies installed." -ForegroundColor Green
} else {
    Write-Warning "requirements.txt not found."
}

Write-Host "`n=== Setup complete ===" -ForegroundColor Cyan
Write-Host "Next: .\scripts\start.ps1" -ForegroundColor Gray
