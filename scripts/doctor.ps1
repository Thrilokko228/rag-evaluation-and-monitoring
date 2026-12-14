<#
.SYNOPSIS
    Doctor / environment diagnostics for RAG Evaluation and Monitoring.
.DESCRIPTION
    Checks Python, Ollama, dependencies, and disk space.
#>
$ErrorActionPreference = "Continue"
$projectDir = Resolve-Path (Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Definition) "..")
$venvPython = Join-Path $projectDir ".venv\Scripts\python.exe"

Write-Host "=== RAG Evaluation and Monitoring - Doctor ===" -ForegroundColor Cyan
Write-Host "Project: $projectDir" -ForegroundColor Gray

Write-Host "`n-- Python --" -ForegroundColor Cyan
if (Get-Command python -ErrorAction SilentlyContinue) {
    python --version
} else {
    Write-Host "Python not found on PATH." -ForegroundColor Red
}

Write-Host "`n-- Virtual environment --" -ForegroundColor Cyan
if (Test-Path $venvPython) {
    & $venvPython --version
    Write-Host "venv OK" -ForegroundColor Green
} else {
    Write-Host "venv not found. Run setup.ps1." -ForegroundColor Yellow
}

Write-Host "`n-- Key Python packages (venv) --" -ForegroundColor Cyan
if (Test-Path $venvPython) {
    & $venvPython -m pip list 2>$null | Select-String -Pattern "streamlit|plotly|pypdf|PyMuPDF|chromadb|pytest|fpdf2" -SimpleMatch
} else {
    Write-Host "Cannot check (no venv)." -ForegroundColor Yellow
}

Write-Host "`n-- Ollama --" -ForegroundColor Cyan
if (Get-Command ollama -ErrorAction SilentlyContinue) {
    ollama --version
    Write-Host "`nInstalled models:" -ForegroundColor Gray
    ollama list 2>$null
} else {
    Write-Host "Ollama not found. Install from https://ollama.com" -ForegroundColor Yellow
}

Write-Host "`n-- Disk space --" -ForegroundColor Cyan
Get-PSDrive C, E | Select-Object Name, @{N="UsedGB";E={[math]::Round($_.Used/1GB,2)}}, @{N="FreeGB";E={[math]::Round($_.Free/1GB,2)}} | Format-Table -AutoSize

Write-Host "`n=== Doctor complete ===" -ForegroundColor Cyan
