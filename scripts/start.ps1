<#
.SYNOPSIS
    Start the RAG Evaluation and Monitoring Streamlit application.
.DESCRIPTION
    Activates the virtual environment and runs `streamlit run app.py`.
#>
$ErrorActionPreference = "Stop"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$projectDir = Resolve-Path (Join-Path $scriptDir "..")
$venvPython = Join-Path $venvDir = Join-Path $projectDir ".venv\Scripts\python.exe"

Write-Host "=== RAG Evaluation and Monitoring - Start ===" -ForegroundColor Cyan
Write-Host "Project directory: $projectDir" -ForegroundColor Gray

if (-not (Test-Path $venvPython)) {
    Write-Error "Virtual environment not found. Run .\scripts\setup.ps1 first."
}

Set-Location $projectDir

Write-Host "Starting Streamlit at http://localhost:8501 ..." -ForegroundColor Green
Write-Host "Press Ctrl+C to stop." -ForegroundColor Gray

& $venvPython -m streamlit run app.py --server.port 8501
