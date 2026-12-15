(() => {
"use strict";
const $ = id => document.getElementById(id);
document.addEventListener("DOMContentLoaded", () => {
 const urlInput=$("rag-api-url"), keyInput=$("rag-api-key"), status=$("rag-status"), pill=$("connection-pill"), help=$("rag-connection-help");
 if(!urlInput||!status)return;
 urlInput.value=window.RAG_API_BASE||"";
 const base=()=>((urlInput.value||"").trim().replace(/\/+$/,""));
 const headers=(extra={})=>{const h={...extra};const key=(keyInput.value||"").trim();if(key)h.Authorization="Bearer "+key;return h};
 const setConnection=(state,label)=>{if(pill){pill.className="connection-pill "+state;pill.innerHTML="<span></span> "+label}};
 async function request(path,options={}) {
  if(!base())throw new Error("Backend URL is empty. Enter the private Tailscale HTTPS address.");
  const timeoutMs=options.timeoutMs||15000,fetchOptions={...options};delete fetchOptions.timeoutMs;
  const controller=new AbortController(),timer=window.setTimeout(()=>controller.abort(),timeoutMs);
  try {
   const response=await fetch(base()+path,{...fetchOptions,headers:headers(options.headers||{}),mode:"cors",credentials:"omit",signal:controller.signal});
   const data=await response.json().catch(()=>({}));
   if(!response.ok)throw new Error(data.detail||data.error||("HTTP "+response.status));
   return data;
  } catch(error) {
   if(error.name==="AbortError")throw new Error("Request timed out after "+Math.round(timeoutMs/1000)+" seconds. Check that the local API and Ollama are running, then retry.");
   if(error instanceof TypeError)throw new Error("The browser could not establish a CORS-readable connection. Confirm this device and the Windows PC are both connected to the same Tailscale network, then verify FastAPI is listening locally and Serve forwards HTTPS :8443 to 127.0.0.1:8010. If the health URL opens directly but this check fails, review RAG_CORS_ORIGINS.");
   throw error;
  } finally {window.clearTimeout(timer)}
 }
 function failed(prefix,error){status.textContent=prefix+error.message;status.style.color="#ffaaaa";setConnection("offline","BACKEND OFFLINE");if(help)help.hidden=false}
 async function loadDocuments(){const out=$("rag-documents");try{const d=await request("/api/documents");out.textContent=d.documents&&d.documents.length?d.documents.map(x=>x.filename+" · "+x.pages+" pages · "+x.chunks+" chunks").join("\n"):"No PDFs indexed yet"}catch(e){out.textContent="Could not load documents: "+e.message}}
 $("rag-check").addEventListener("click",async()=>{
  const button=$("rag-check");button.disabled=true;button.textContent="Checking…";status.textContent="Checking the lightweight API health endpoint…";status.style.color="#f0cf88";
  try{const d=await request("/health");status.textContent="API reachable · process healthy · version "+(d.version||"unknown")+". Loading your local document list…";status.style.color="#79e3b1";setConnection("online","API REACHABLE");if(help)help.hidden=true;await loadDocuments()}
  catch(e){failed("Connection failed: ",e)}finally{button.disabled=false;button.textContent="Check connection ↗"}
 });
 $("rag-upload").addEventListener("click",async()=>{
  const file=$("rag-pdf").files[0],button=$("rag-upload"),out=$("rag-documents");
  if(!file){out.textContent="Choose a PDF file first.";return}if(file.type!=="application/pdf"&&!file.name.toLowerCase().endsWith(".pdf")){out.textContent="Only PDF files are supported.";return}
  button.disabled=true;button.textContent="Indexing…";out.textContent="Uploading and indexing "+file.name+"…";
  try{const form=new FormData();form.append("file",file);const d=await request("/api/documents",{method:"POST",body:form});out.textContent=d.status==="duplicate"?"This PDF is already indexed.":"Indexed "+d.document.filename+" · "+d.document.pages+" pages · "+d.document.chunks+" chunks · "+d.latency_ms+" ms";await loadDocuments()}
  catch(e){out.textContent="Upload failed: "+e.message}finally{button.disabled=false;button.textContent="Upload and index"}
 });
 $("rag-ask").addEventListener("click",async()=>{
  const q=$("rag-question").value.trim(),out=$("rag-answer"),button=$("rag-ask");if(!q){out.textContent="Enter a question first.";return}
  button.disabled=true;button.textContent="Retrieving…";out.textContent="Retrieving evidence and querying your local Ollama model…";
  try{const d=await request("/api/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({question:q,top_k:5}),timeoutMs:180000});const sources=(d.sources||[]).map(s=>s.document_name+", page "+s.page_number+" · similarity "+Number(s.similarity).toFixed(3)+"\n"+s.text).join("\n\n");out.textContent=d.answer+(sources?"\n\nSOURCES\n"+sources:"\n\nNo source references were returned.")+"\n\nModel: "+(d.model||"not reported")+" · Retrieval: "+(d.retrieval_latency_ms??"—")+" ms · Generation: "+(d.generation_latency_ms??"—")+" ms"}
  catch(e){out.textContent="Chat failed: "+e.message}finally{button.disabled=false;button.textContent="Ask Ollama"}
 });
 $("rag-monitor").addEventListener("click",async()=>{const out=$("rag-monitor-data"),button=$("rag-monitor");button.disabled=true;button.textContent="Refreshing…";out.textContent="Loading monitoring data…";try{out.textContent=JSON.stringify(await request("/api/monitoring"),null,2)}catch(e){out.textContent="Monitoring unavailable: "+e.message}finally{button.disabled=false;button.textContent="Refresh monitoring ↻"}});
 $("rag-evaluate").addEventListener("click",async()=>{const file=$("rag-eval-csv").files[0],out=$("rag-eval-result"),button=$("rag-evaluate");if(!file){out.textContent="Choose a CSV dataset first.";return}button.disabled=true;button.textContent="Evaluating…";out.textContent="Running evaluation on the private backend…";try{const d=await request("/api/evaluate",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({csv_text:await file.text(),dataset_name:file.name})});out.textContent="Questions evaluated: "+d.num_questions+"\n\nAVERAGE METRICS (PROXY SCORES)\n"+JSON.stringify(d.averages,null,2)+"\n\n"+(d.metric_note||"Metrics returned by the configured local evaluation pipeline.")}catch(e){out.textContent="Evaluation failed: "+e.message}finally{button.disabled=false;button.textContent="Run evaluation ↗"}});
});
})();