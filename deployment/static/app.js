// RAG Evaluation and Monitoring — Static Demo JS

document.addEventListener("DOMContentLoaded", () => {
  // Sample retrieval latency chart (canvas-based bar chart)
  const canvas = document.getElementById("latencyChart");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");

  // Resolve display size (handle HiDPI)
  const dpr = window.devicePixelRatio || 1;
  const displayWidth = 700;
  const displayHeight = 240;
  canvas.width = displayWidth * dpr;
  canvas.height = displayHeight * dpr;
  ctx.scale(dpr, dpr);
  canvas.style.width = displayWidth + "px";
  canvas.style.height = displayHeight + "px";

  const labels = ["Q1: What is RAG?", "Q2: Capital of France?", "Q3: Largest planet?", "Q4: Who wrote Romeo?", "Q5: Photosynthesis?"];
  const values = [145, 98, 112, 130, 158]; // ms (sample/demo data)

  const padding = { top: 30, right: 30, bottom: 40, left: 50 };
  const width = displayWidth - padding.left - padding.right;
  const height = displayHeight - padding.top - padding.bottom;
  const maxVal = Math.max(...values) * 1.25;

  // Axes
  ctx.strokeStyle = "#25305a";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(padding.left, padding.top);
  ctx.lineTo(padding.left, padding.top + height);
  ctx.lineTo(padding.left + width, padding.top + height);
  ctx.stroke();

  // Labels & title already in HTML; draw axis ticks
  ctx.fillStyle = "#9fb0d1";
  ctx.font = "11px Inter, sans-serif";
  ctx.textAlign = "center";
  values.forEach((v, i) => {
    const x = padding.left + (i + 0.5) * (width / values.length);
    // bar
    const barH = (v / maxVal) * height;
    const barW = (width / values.length) * 0.6;
    const grad = ctx.createLinearGradient(x, padding.top + height - barH, x, padding.top + height);
    grad.addColorStop(0, "#22d3ee");
    grad.addColorStop(1, "#3b82f6");
    ctx.fillStyle = grad;
    ctx.fillRect(x - barW / 2, padding.top + height - barH, barW, barH);
    // value label
    ctx.fillStyle = "#e8eefb";
    ctx.fillText(v + " ms", x, padding.top + height - barH - 8);
    // x label
    ctx.fillStyle = "#9fb0d1";
    ctx.fillText(labels[i], x, padding.top + height + 18);
  });

  // y axis max label
  ctx.fillStyle = "#9fb0d1";
  ctx.textAlign = "right";
  ctx.fillText(Math.round(maxVal) + " ms", padding.left - 8, padding.top + 10);
});

/* Live local RAG connection panel */
document.addEventListener("DOMContentLoaded", () => {
  const hero = document.querySelector(".hero");
  if (!hero || document.getElementById("live-rag-panel")) return;
  const panel = document.createElement("section");
  panel.id = "live-rag-panel";
  panel.className = "section";
  panel.innerHTML = `
    <h2>Live RAG Workspace</h2>
    <p class="section-note">Connects to your private Windows backend through Tailscale. Your PDFs and Ollama model stay on your PC.</p>
    <div style="background:#101a35;border:1px solid #2b3c67;border-radius:14px;padding:20px;color:#e8eefb">
      <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:end">
        <label style="flex:2;min-width:240px">Backend URL
          <input id="rag-api-url" type="url" style="display:block;width:100%;padding:11px;margin-top:6px;border-radius:8px;border:1px solid #41557f;background:#0a1228;color:white" />
        </label>
        <label style="flex:1;min-width:180px">Optional API key
          <input id="rag-api-key" type="password" placeholder="Only if configured" style="display:block;width:100%;padding:11px;margin-top:6px;border-radius:8px;border:1px solid #41557f;background:#0a1228;color:white" />
        </label>
        <button id="rag-check" class="btn" type="button">Check connection</button>
      </div>
      <p id="rag-status" role="status" style="margin:14px 0;color:#fbbf24">Not checked yet. Connect to Tailscale, then check the backend.</p>\n      <div id="rag-connection-help" hidden style="background:#241923;border:1px solid #70404b;border-radius:10px;padding:12px;margin:12px 0;color:#fbd5dc;font-size:13px"><strong>Connection checklist</strong><ol style="margin:8px 0 0 20px"><li>Wake the Windows PC and sign in to the same Tailscale network.</li><li>Start the local RAG API and confirm <code>http://127.0.0.1:8010/health</code> responds.</li><li>Confirm Tailscale Serve maps HTTPS port 8443 to local port 8010.</li><li>Reload this page and check the connection again. Keep the backend private; do not enable Funnel.</li></ol></div>
      <hr style="border-color:#29385e;margin:18px 0">
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:18px">
        <div>
          <h3>1. Upload PDF</h3>
          <input id="rag-pdf" type="file" accept="application/pdf,.pdf" style="display:block;margin:12px 0;color:#dbeafe">
          <button id="rag-upload" class="btn" type="button">Upload and index PDF</button>
          <div id="rag-documents" style="margin-top:12px;font-size:13px;color:#b7c7e6"></div>
        </div>
        <div>
          <h3>2. Ask your documents</h3>
          <textarea id="rag-question" rows="3" placeholder="Ask a question answered by your uploaded PDF..." style="width:100%;box-sizing:border-box;padding:11px;margin:12px 0;border-radius:8px;border:1px solid #41557f;background:#0a1228;color:white"></textarea>
          <button id="rag-ask" class="btn" type="button">Ask Ollama</button>
          <div id="rag-answer" style="white-space:pre-wrap;margin-top:12px;font-size:14px;color:#e8eefb"></div>
        </div>
      </div>
      <hr style="border-color:#29385e;margin:18px 0">
      <div style="display:flex;gap:12px;align-items:center;flex-wrap:wrap">
        <h3 style="margin:0">3. Live LLMOps / RAGOps monitoring</h3>
        <button id="rag-monitor" class="btn" type="button">Refresh monitoring</button>
      </div>
      <pre id="rag-monitor-data" style="white-space:pre-wrap;overflow-wrap:anywhere;background:#080f21;padding:12px;border-radius:8px;color:#b7f7e6;margin-top:12px">No live monitoring data loaded.</pre>
      <hr style="border-color:#29385e;margin:18px 0">
      <h3>4. Run live RAG evaluation</h3>
      <p style="font-size:13px;color:#b7c7e6">CSV columns required: question, reference. Optional: reference_contexts, ground_truth.</p>
      <input id="rag-eval-csv" type="file" accept=".csv,text/csv" style="display:block;margin:12px 0;color:#dbeafe">
      <button id="rag-evaluate" class="btn" type="button">Evaluate CSV dataset</button>
      <pre id="rag-eval-result" style="white-space:pre-wrap;overflow-wrap:anywhere;background:#080f21;padding:12px;border-radius:8px;color:#b7f7e6;margin-top:12px">No evaluation run yet.</pre>
    </div>`;
  hero.insertAdjacentElement("afterend", panel);

  const urlInput = document.getElementById("rag-api-url");
  const keyInput = document.getElementById("rag-api-key");
  const status = document.getElementById("rag-status");
  const base = () => (urlInput.value || "").trim().replace(/\/+$/, "");
  urlInput.value = window.RAG_API_BASE || "";
  const headers = () => {
    const h = {};
    if (keyInput.value.trim()) h.Authorization = "Bearer " + keyInput.value.trim();
    return h;
  };
  async function request(path, options = {}) {
    if (!base()) throw new Error("The private backend URL is empty. Check the configured Tailscale HTTPS address.");
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 20000);
    try {
      const response = await fetch(base() + path, {
        ...options,
        headers: {...headers(), ...(options.headers || {})},
        mode: "cors",
        credentials: "omit",
        signal: options.signal || controller.signal
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || data.error || ("HTTP " + response.status));
      return data;
    } catch (error) {
      if (error.name === "AbortError") throw new Error("The backend did not respond within 20 seconds. Check that the PC is awake and FastAPI is running.");
      if (error instanceof TypeError) throw new Error("The browser cannot reach the private backend. Confirm Tailscale is connected on this device, the PC is online, and Tailscale Serve is active on HTTPS port 8443. Browser CORS or DNS/network policy can also block the request.");
      throw error;
    } finally {
      clearTimeout(timeoutId);
    }
  }
  async function check() {
    status.textContent = "Checking API, Ollama and vector database...";
    status.style.color = "#fbbf24";
    try {
      const d = await request("/health");
      status.textContent = "API online • Ollama: " + d.ollama.status + " (" + d.ollama.model + ") • Vector DB: " + d.vector_store.provider + " • Indexed chunks: " + d.vector_store.chunks + " • Embeddings: " + d.embeddings;
      status.style.color = d.ollama.status === "online" ? "#86efac" : "#fbbf24";
      await loadDocuments();
    } catch (e) {
      status.textContent = "Private backend not reachable: " + e.message + " Backend: " + (base() || "not configured");
      status.style.color = "#fca5a5";
      const help = document.getElementById("rag-connection-help");
      if (help) help.hidden = false;
    }
  }
  async function loadDocuments() {
    try {
      const d = await request("/api/documents");
      document.getElementById("rag-documents").textContent = d.documents.length
        ? d.documents.map(x => x.filename + " • " + x.pages + " pages • " + x.chunks + " chunks").join("\n")
        : "No PDFs indexed yet.";
    } catch (e) { document.getElementById("rag-documents").textContent = e.message; }
  }
  document.getElementById("rag-check").addEventListener("click", check);
  document.getElementById("rag-upload").addEventListener("click", async () => {
    const file = document.getElementById("rag-pdf").files[0];
    if (!file) { alert("Choose a PDF first."); return; }
    const button = document.getElementById("rag-upload"); button.disabled = true; button.textContent = "Indexing...";
    try {
      const form = new FormData(); form.append("file", file);
      const d = await request("/api/documents", {method:"POST", body:form});
      status.textContent = d.status === "duplicate" ? "This PDF is already indexed." : "PDF indexed: " + d.document.chunks + " chunks in " + d.latency_ms + " ms.";
      await loadDocuments();
    } catch (e) { status.textContent = "Upload failed: " + e.message; status.style.color = "#fca5a5"; }
    finally { button.disabled = false; button.textContent = "Upload and index PDF"; }
  });
  document.getElementById("rag-ask").addEventListener("click", async () => {
    const question = document.getElementById("rag-question").value.trim();
    if (!question) return;
    const out = document.getElementById("rag-answer"); out.textContent = "Retrieving evidence and querying Ollama...";
    try {
      const d = await request("/api/chat", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({question,top_k:5})});
      out.textContent = d.answer + "\n\nSources:\n" + d.sources.map(s => s.document_name + ", page " + s.page_number + " (similarity " + Number(s.similarity).toFixed(3) + ")\n" + s.text).join("\n\n") + "\n\nModel: " + d.model + " • Retrieval: " + d.retrieval_latency_ms + " ms • Generation: " + d.generation_latency_ms + " ms";
    } catch (e) { out.textContent = "Chat failed: " + e.message; }
  });
  document.getElementById("rag-monitor").addEventListener("click", async () => {
    const out = document.getElementById("rag-monitor-data"); out.textContent = "Loading...";
    try { out.textContent = JSON.stringify(await request("/api/monitoring"), null, 2); }
    catch (e) { out.textContent = "Monitoring unavailable: " + e.message; }
  });
  document.getElementById("rag-evaluate").addEventListener("click", async () => {
    const file = document.getElementById("rag-eval-csv").files[0];
    const out = document.getElementById("rag-eval-result");
    if (!file) { out.textContent = "Choose a CSV dataset first."; return; }
    out.textContent = "Running evaluation...";
    try {
      const csv_text = await file.text();
      const d = await request("/api/evaluate", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({csv_text,dataset_name:file.name})});
      out.textContent = "Questions evaluated: " + d.num_questions + "\n\nAverage metrics (proxy scores):\n" + JSON.stringify(d.averages,null,2) + "\n\n" + d.metric_note;
    } catch (e) { out.textContent = "Evaluation failed: " + e.message; }
  });
  // Do not auto-probe a private endpoint until the visitor explicitly requests it.
});
