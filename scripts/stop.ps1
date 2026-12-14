<#
.SYNOPSIS
    Stop the RAG Evaluation and Monitoring Streamlit application.
.DESCRIPTION
    Terminates running streamlit processes.
#>
$ErrorActionPreference = "Continue"

Write-Host "=== RAG Evaluation and Monitoring - Stop ===" -ForegroundColor Cyan

$processes = Get-Process streamlit -ErrorAction SilentlyContinue
if ($processes) {
    $processes | Stop-Process -Force
    Write-Host "Stopped streamlit process(es)." -ForegroundColor Green
} else {
    Write-Host "No streamlit process running." -ForegroundColor Gray
}
