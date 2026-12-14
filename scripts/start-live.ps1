$ErrorActionPreference = "Stop"
$projectDir = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$python = Join-Path $projectDir ".venv\Scripts\python.exe"
$logs = Join-Path $projectDir "logs"
New-Item -ItemType Directory -Force -Path $logs | Out-Null
if (-not (Test-Path $python)) { throw "Virtual environment missing. Run .\scripts\setup.ps1 first." }
if (-not (Get-Command tailscale -ErrorAction SilentlyContinue)) { throw "Tailscale CLI is not installed or not on PATH." }

# Start Ollama if its local API is not already responding.
if (Get-Command ollama -ErrorAction SilentlyContinue) {
  try { Invoke-RestMethod "http://127.0.0.1:11434/api/tags" -TimeoutSec 2 | Out-Null }
  catch {
    Start-Process -FilePath (Get-Command ollama).Source -ArgumentList "serve" -WindowStyle Hidden
    Start-Sleep -Seconds 4
  }
  try {
    $tags = Invoke-RestMethod "http://127.0.0.1:11434/api/tags" -TimeoutSec 4
    if (-not ($tags.models.name -contains "qwen2.5:3b")) { Write-Warning "Ollama is online, but qwen2.5:3b is not installed. Install it once with: ollama pull qwen2.5:3b" }
  } catch { Write-Warning "Ollama API is not responding. The API will start in evidence-only mode until Ollama is available." }
} else { Write-Warning "Ollama CLI not found. The API will start without live generation." }

Set-Location $projectDir
$existing = Get-NetTCPConnection -LocalPort 8010 -State Listen -ErrorAction SilentlyContinue
if (-not $existing) {
  Start-Process -FilePath $python -ArgumentList @("-m","uvicorn","api:app","--host","127.0.0.1","--port","8010") -WorkingDirectory $projectDir -WindowStyle Hidden -RedirectStandardOutput (Join-Path $logs "api.out.log") -RedirectStandardError (Join-Path $logs "api.err.log")
}
$ready = $false
for ($i=0; $i -lt 30; $i++) {
  Start-Sleep -Seconds 1
  try { $health = Invoke-RestMethod "http://127.0.0.1:8010/health" -TimeoutSec 3; $ready = $true; break } catch {}
}
if (-not $ready) { throw "RAG API did not become healthy. Check logs\api.err.log" }

# Separate HTTPS port so the existing JR.BUDDY Tailscale HTTPS service on 443 is not overwritten.
& tailscale serve --bg --https=8443 http://127.0.0.1:8010
if ($LASTEXITCODE -ne 0) { throw "Tailscale Serve configuration failed." }

Write-Host ""
Write-Host "RAG API is running locally: http://127.0.0.1:8010" -ForegroundColor Green
Write-Host "Private HTTPS endpoint: https://thrilokkotapati.tail9e9f91.ts.net:8443" -ForegroundColor Cyan
Write-Host "Health: https://thrilokkotapati.tail9e9f91.ts.net:8443/health"
Write-Host "Only devices signed in to your Tailscale network can reach this endpoint."
