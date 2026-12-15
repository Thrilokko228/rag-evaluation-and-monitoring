# Live RAG backend deployment

## Architecture
Public Hugging Face Static frontend -> private Tailscale HTTPS (port 8443) -> FastAPI (127.0.0.1:8010) -> existing PDF/chunking/embedding/ChromaDB/RAG/Ollama/SQLite modules.

Ollama remains bound to localhost (11434); do not expose that port publicly. The API is bound to 127.0.0.1 and Tailscale Serve is the only remote ingress.

## One-time local setup
1. Run `.\scripts\setup.ps1` if the project virtual environment is not ready. The setup installs requirements including FastAPI, Uvicorn and multipart support.
2. Confirm Ollama is running and `ollama list` includes `qwen2.5:3b`.
3. Run `.\scripts\start-live.ps1` from PowerShell. It starts the API, waits for /health, then configures Tailscale HTTPS on port 8443. It intentionally uses a separate HTTPS port to avoid changing an existing Tailscale Serve service on 443.
4. Open the Hugging Face website from a device signed in to the same Tailscale network. The public static site is accessible to everyone, but its live backend is private to your tailnet.

## API endpoints
- GET /health (lightweight liveness check; does not load models)
- GET /ready (authenticated deep readiness check for Ollama, embeddings and ChromaDB)
- GET /api/documents
- POST /api/documents (multipart field: file; PDF only; 20 MB default limit)
- POST /api/chat (JSON: question, optional top_k)
- POST /api/evaluate (JSON: csv_text, optional dataset_name)
- GET /api/monitoring

## Security
- Tailscale authentication is the access boundary. Do not create a public Funnel or port-forward 8010/11434.
- Optional extra API key: set environment variable RAG_API_KEY before starting the API and enter the same key in the website's API key field.
- CORS is restricted to the Hugging Face static frontend origin by default.
- Uploaded PDFs and ChromaDB/SQLite data remain on the host PC under the configured RAG_DATA_DIR.
- Keep the PC awake and connected to Tailscale for live website access.

## Browser connection troubleshooting
- `Failed to fetch` usually means the browser cannot reach the private Tailscale endpoint; it is not evidence that the PDF index or SQLite data was deleted.
- Confirm the Windows PC is awake and connected to the tailnet.
- Confirm `http://127.0.0.1:8010/health` responds locally.
- Confirm `tailscale serve status` shows HTTPS port 8443 forwarding to `http://127.0.0.1:8010`.
- Open the static website from the same tailnet-connected browser and retry its connection check.
- The API key field is optional unless `RAG_API_KEY` was configured. Never commit the key to GitHub or the public Space.

## Limitations
This is a private, PC-hosted deployment, not an always-on public cloud backend. If the PC is off, asleep, or disconnected, the frontend cannot reach the live API. The API's metric implementations remain explicitly labelled proxy metrics, not official RAGAS scores.
