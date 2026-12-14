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
