$ErrorActionPreference = "Stop"
$projectDir = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$python = Join-Path $projectDir ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { throw "Virtual environment missing. Run .\scripts\setup.ps1 first." }
Set-Location $projectDir
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) { Write-Warning "Ollama CLI not found. API will start, but generation will be offline." }
else {
  $models = & ollama list 2>$null
  if ($models -notmatch "qwen2.5:3b") { Write-Warning "qwen2.5:3b is not installed. Run: ollama pull qwen2.5:3b" }
}
Write-Host "Starting RAG API on http://127.0.0.1:8010" -ForegroundColor Cyan
Write-Host "OpenAPI docs: http://127.0.0.1:8010/docs"
& $python -m uvicorn api:app --host 127.0.0.1 --port 8010
