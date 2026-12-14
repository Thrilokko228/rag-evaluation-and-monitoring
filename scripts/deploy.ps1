<#
.SYNOPSIS
    Deploy RAG Evaluation and Monitoring assets.
.DESCRIPTION
    Prepares and copies static demo files for Hugging Face Static Space deployment.
    Prints the manual steps needed to create the GitHub repo and HF repos.
#>
$ErrorActionPreference = "Stop"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$projectDir = Resolve-Path (Join-Path $scriptDir "..")

Write-Host "=== RAG Evaluation and Monitoring - Deploy ===" -ForegroundColor Cyan
Write-Host "Project: $projectDir" -ForegroundColor Gray

Write-Host "`nStatic demo files:" -ForegroundColor Cyan
Get-ChildItem "$projectDir\deployment\static" | ForEach-Object { Write-Host "  $($_.Name)" }

Write-Host "`nManual steps remaining:" -ForegroundColor Yellow
Write-Host " 1. Create GitHub repo: rag-evaluation-and-monitoring (public)"
Write-Host " 2. Push source code to main branch"
Write-Host " 3. Create Hugging Face Model repo: rag-evaluation-embedding-model"
Write-Host " 4. Create Hugging Face Space (Static): rag-evaluation-and-monitoring"
Write-Host " 5. Upload deployment/static/* to the HF Space"
Write-Host " 6. Replace placeholder URLs in deployment/static/index.html with real links"

Write-Host "`nNote: Full Streamlit app runs locally only (Ollama required for LLM)." -ForegroundColor Gray
Write-Host "=== Deploy prep complete ===" -ForegroundColor Cyan
