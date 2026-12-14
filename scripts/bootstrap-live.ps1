# One-time bootstrap: clone/update project, install dependencies, start Ollama/API, and enable private Tailscale HTTPS.
$ErrorActionPreference = "Stop"
$projectDir = "E:\gen_ai_ml projects\RAG_Evaluation_and_Monitoring"
$repoUrl = "https://github.com/Thrilokko228/rag-evaluation-and-monitoring.git"
$tailnetUrl = "https://thrilokkotapati.tail9e9f91.ts.net:8443"

Write-Host "=== RAG Evaluation: bootstrap live private backend ===" -ForegroundColor Cyan
if (-not (Test-Path "E:\")) { throw "E: drive is not available." }
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw "Git is required. Install Git for Windows first." }
if (-not (Get-Command tailscale -ErrorAction SilentlyContinue)) { throw "Tailscale is required. Install and sign in to your tailnet first." }

if (-not (Test-Path $projectDir)) {
  git clone $repoUrl $projectDir
  if ($LASTEXITCODE -ne 0) { throw "Git clone failed." }
} elseif (Test-Path (Join-Path $projectDir ".git")) {
  Push-Location $projectDir
  try {
    $dirty = git status --porcelain
    if ($dirty) { throw "Local project has uncommitted changes. Nothing was overwritten. Commit/stash them, then rerun this script." }
    git pull --ff-only
    if ($LASTEXITCODE -ne 0) { throw "Git fast-forward update failed." }
  } finally { Pop-Location }
} else {
  throw "$projectDir already exists but is not a Git checkout. Nothing was overwritten."
}

Set-Location $projectDir
$python = Join-Path $projectDir ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
  if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3.11 -m venv (Join-Path $projectDir ".venv")
  } else {
    & python -m venv (Join-Path $projectDir ".venv")
  }
  if ($LASTEXITCODE -ne 0) { throw "Python virtual environment creation failed." }
}
$python = Join-Path $projectDir ".venv\Scripts\python.exe"
& $python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed." }
& $python -m pip install -r (Join-Path $projectDir "requirements.txt")
if ($LASTEXITCODE -ne 0) { throw "Project dependencies installation failed." }

# Start Ollama if needed, without downloading any model automatically.
if (Get-Command ollama -ErrorAction SilentlyContinue) {
  try { Invoke-RestMethod "http://127.0.0.1:11434/api/tags" -TimeoutSec 2 | Out-Null }
  catch { Start-Process -FilePath (Get-Command ollama).Source -ArgumentList "serve" -WindowStyle Hidden; Start-Sleep -Seconds 5 }
  try {
    $tags = Invoke-RestMethod "http://127.0.0.1:11434/api/tags" -TimeoutSec 5
    if (-not ($tags.models.name -contains "qwen2.5:3b")) { Write-Warning "qwen2.5:3b is not installed. Run 'ollama pull qwen2.5:3b' once to enable live generation." }
    else { Write-Host "Ollama and qwen2.5:3b are available." -ForegroundColor Green }
  } catch { Write-Warning "Ollama is not responding; API will use its clearly labelled evidence-only fallback." }
} else { Write-Warning "Ollama CLI not found; install/start Ollama to enable model generation." }

New-Item -ItemType Directory -Force -Path (Join-Path $projectDir "logs") | Out-Null
try { Invoke-RestMethod "http://127.0.0.1:8010/health" -TimeoutSec 2 | Out-Null; Write-Host "Existing RAG API is already running." -ForegroundColor Green }
catch {
  Start-Process -FilePath $python -ArgumentList @("-m","uvicorn","api:app","--host","127.0.0.1","--port","8010") -WorkingDirectory $projectDir -WindowStyle Hidden -RedirectStandardOutput (Join-Path $projectDir "logs\api.out.log") -RedirectStandardError (Join-Path $projectDir "logs\api.err.log")
}
$ready = $false
for ($i=0; $i -lt 45; $i++) {
  Start-Sleep -Seconds 1
  try { $health = Invoke-RestMethod "http://127.0.0.1:8010/health" -TimeoutSec 3; $ready = $true; break } catch {}
}
if (-not $ready) { throw "FastAPI did not become healthy. Inspect logs\api.err.log." }

& tailscale serve --bg --https=8443 http://127.0.0.1:8010
if ($LASTEXITCODE -ne 0) { throw "Tailscale Serve setup failed. Run PowerShell as Administrator and confirm HTTPS is enabled in your tailnet." }

Write-Host ""
Write-Host "LOCAL API: http://127.0.0.1:8010/health" -ForegroundColor Green
Write-Host "PRIVATE API: $tailnetUrl/health" -ForegroundColor Cyan
try {
  $remote = Invoke-RestMethod "$tailnetUrl/health" -TimeoutSec 10
  Write-Host ("REMOTE HEALTH VERIFIED: API={0}; Ollama={1}; VectorDB={2}; chunks={3}" -f $remote.api,$remote.ollama.status,$remote.vector_store.provider,$remote.vector_store.chunks) -ForegroundColor Green
} catch {
  Write-Warning "Local API started, but remote Tailscale health could not be verified from this PC. Check 'tailscale serve status' and tailnet HTTPS."
}
Write-Host "Open the Hugging Face Space from a device connected to this same Tailscale network."
Write-Host "Do not enable Funnel or expose ports 8010/11434 publicly."
