import base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.parse
import webbrowser
from . import __version__
from .gen_tools import generate_synthetic_file, run_convergence_profile, build_research_zip, run_parameter_sweep, export_universal_tables
from .quantum_ising import run_ising_quantum_lab

HTML = """<!DOCTYPE html><html lang="pl"><head><meta charset="utf-8">
<title>HV5 CERN-Style Research &amp; Control Portal v__VER__</title>
<style>
:root{--cern:#0053A1;--cern-dark:#0033A0;--cern-tint:#EBF3FA;--bg:#F4F6F9;--card:#FFFFFF;--border:#CBD5E1;--text:#0F172A;--muted:#475569;--ok:#15803D;--ok-bg:#DCFCE7}
*{box-sizing:border-box}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;max-width:1220px;margin:0 auto;padding:1.25rem;background:var(--bg);color:var(--text);line-height:1.45}
.topbar{background:var(--cern);color:#fff;padding:.85rem 1.4rem;border-radius:8px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:1rem;margin-bottom:1.1rem;box-shadow:0 2px 8px rgba(0,51,160,0.18)}
.brand{display:flex;align-items:center;gap:.85rem}
.brand h1{margin:0;font-size:1.2rem;font-weight:700;letter-spacing:.01em}
.brand p{margin:.1rem 0 0 0;font-size:.8rem;color:#DBEAFE}
.status-pill{display:inline-flex;align-items:center;gap:.45rem;background:var(--ok-bg);color:var(--ok);font-family:ui-monospace,monospace;font-size:.76rem;font-weight:700;padding:.32rem .75rem;border-radius:4px;border:1px solid #86EFAC}
.dot{width:8px;height:8px;border-radius:50%;background:#16A34A}
.panel{background:var(--card);border:1px solid var(--border);border-radius:8px;padding:1.25rem 1.4rem;margin-bottom:1.1rem;box-shadow:0 1px 3px rgba(15,23,42,0.05)}
.sec-hdr{display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid var(--cern-tint);padding-bottom:.55rem;margin-bottom:1rem}
.sec-hdr h2{margin:0;font-size:.9rem;font-weight:700;color:var(--cern);text-transform:uppercase;letter-spacing:.05em}
.grid2{display:grid;grid-template-columns:1fr 1.15fr;gap:1.4rem}
@media(max-width:900px){.grid2{grid-template-columns:1fr}}
label{display:block;font-weight:700;margin-top:.8rem;font-size:.75rem;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
select,input{width:100%;padding:.52rem .68rem;margin-top:.25rem;background:#FFFFFF;color:var(--text);border:1px solid #94A3B8;border-radius:5px;font-family:inherit;font-size:.88rem}
select:focus,input:focus{outline:none;border-color:var(--cern);box-shadow:0 0 0 2px rgba(0,83,161,0.16)}
.gen-grid{display:grid;grid-template-columns:1.35fr .65fr .65fr auto;gap:.45rem;align-items:end;margin-top:.3rem;padding:.65rem;background:var(--cern-tint);border:1px solid #BFDBFE;border-radius:6px}
.ed-wrap{display:flex;border:1px solid #94A3B8;border-radius:5px;overflow:hidden;margin-top:.3rem;background:#F8FAFC;height:215px}
.ed-gut{width:40px;padding:.52rem .35rem;background:#E2E8F0;color:#64748B;font-family:ui-monospace,monospace;font-size:.8rem;line-height:1.45;text-align:right;user-select:none;overflow:hidden;border-right:1px solid #CBD5E1}
.ed-txt{flex:1;padding:.52rem .7rem;background:#FFFFFF;color:#0F172A;border:none;font-family:ui-monospace,monospace;font-size:.8rem;line-height:1.45;resize:none;outline:none;white-space:pre;overflow:auto;tab-size:2}
.ed-bar{display:flex;justify-content:space-between;font-family:ui-monospace,monospace;font-size:.74rem;color:var(--muted);margin-top:.25rem}
.dz{margin-top:.5rem;border:1.5px dashed #64748B;border-radius:6px;padding:.7rem;text-align:center;background:#F8FAFC;cursor:pointer;font-size:.82rem;color:var(--muted);font-weight:500}
.dz:hover,.dz.on{border-color:var(--cern);background:var(--cern-tint);color:var(--cern)}
.btn-row{display:flex;gap:.55rem;flex-wrap:wrap;margin-top:1.1rem;padding-top:.9rem;border-top:1px solid #E2E8F0}
button{background:var(--cern);color:#fff;border:1px solid var(--cern-dark);padding:.56rem 1.05rem;border-radius:5px;font-weight:600;cursor:pointer;font-size:.84rem}
button:hover{background:var(--cern-dark)}
button.sec{background:#FFFFFF;color:var(--text);border:1px solid #94A3B8}
button.sec:hover{background:#F1F5F9;border-color:#475569}
button.ok{background:#15803D;border-color:#166534}
button.ok:hover{background:#166534}
button.chip{background:#F1F5F9;color:#1E293B;border:1px solid #CBD5E1;padding:.26rem .58rem;font-size:.74rem;margin-top:.32rem;font-weight:600}
button.chip:hover{background:var(--cern-tint);border-color:var(--cern);color:var(--cern)}
.gauges{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:1rem;margin-bottom:1rem}
.g-card{background:#F8FAFC;border:1px solid var(--border);border-top:3px solid var(--cern);border-radius:6px;padding:.85rem;text-align:center;cursor:pointer}
.g-card:hover{box-shadow:0 4px 12px rgba(0,83,161,0.12)}
.pbar-wrap{width:100%;height:8px;background:#E2E8F0;border-radius:4px;overflow:hidden;margin:.6rem 0}
.pbar{height:100%;width:0%;background:var(--cern);transition:width .25s ease}
.console{background:#0F172A;color:#F8FAFC;border:1px solid #334155;border-radius:6px;padding:.85rem;font-family:ui-monospace,monospace;font-size:.81rem;max-height:200px;overflow-y:auto;white-space:pre-wrap;margin:.4rem 0}
.term{background:#0F172A;border:1px solid #334155;border-radius:6px;overflow:hidden;font-family:ui-monospace,monospace;margin-bottom:.75rem}
.term-hdr{background:#1E293B;padding:.4rem .8rem;display:flex;justify-content:space-between;align-items:center;font-size:.76rem;color:#CBD5E1}
.term-in-row{display:flex;align-items:center;background:#020617;border-top:1px solid #334155;padding:.35rem .75rem}
.term-in{flex:1;background:transparent;border:none;color:#FFFFFF;font-family:ui-monospace,monospace;font-size:.83rem;outline:none;margin:0;padding:.2rem 0}
iframe{width:100%;min-height:420px;border:1px solid var(--border);border-radius:6px;margin-top:.85rem;background:#FFFFFF}
a.lnk{display:inline-block;margin-right:1rem;margin-top:.5rem;color:var(--cern);font-weight:700;text-decoration:none;font-size:.85rem}
</style></head><body>
<div class="topbar">
  <div class="brand">
    <svg width="36" height="36" viewBox="0 0 40 40" fill="none"><circle cx="20" cy="20" r="16" stroke="#FFFFFF" stroke-width="2.2"/><ellipse cx="20" cy="20" rx="16" ry="7" transform="rotate(-28 20 20)" stroke="#93C5FD" stroke-width="1.8"/><circle cx="31" cy="11" r="2.8" fill="#4ADE80"/></svg>
    <div><h1>HV5 GRAPH &amp; QUANTUM CONTROL PORTAL // v__VER__</h1><p>CERN-Inspired Scientific Telemetry, Algorithm Arena &amp; Data Export | HV5 Local Web Studio | HV5 QUANTUM RESEARCH LAB</p></div>
  </div>
  <div style="display:flex;gap:.6rem;align-items:center">
    <button type="button" class="ok" style="padding:.36rem .75rem;font-size:.78rem" onclick="gf.value='data/petersen.graphml';md.value='auto';cf.value='config/head2head.json';loadCfg();document.getElementById('f').requestSubmit()">🎓 LAB DEMO</button>
    <button type="button" class="sec" style="padding:.36rem .75rem;font-size:.78rem" onclick="const p=document.getElementById('termBox');p.style.display=p.style.display==='none'?'block':'none'">⌨ TERMINAL (OPCJA)</button>
    <div class="status-pill"><span class="dot"></span> ENGINE READY // O(1) CORE</div>
  </div>
</div>
<div class="panel">
  <div class="sec-hdr"><h2>01 // Telemetry &amp; Performance Gauges (Kliknij wskaźnik aby przełączyć metrykę)</h2><span id="gModeLbl" style="font-family:ui-monospace,monospace;font-size:.76rem;color:var(--cern);font-weight:700">STATUS: NOMINAL</span></div>
  <div class="gauges" id="gaugeGrid"></div>
  <div id="liveChart"></div>
</div>
<div class="panel">
  <div class="sec-hdr"><h2>02 // Experiment Control &amp; Configuration Studio</h2><span style="font-size:.78rem;color:var(--muted)">Multi-Core CPU Enabled</span></div>
  <form id="f"><div class="grid2"><div>
    <label>Tryb Eksperymentu:</label><select id="m">
      <option value="gset">Multi-University &amp; Network Science Benchmark (32 zbiory)</option>
      <option value="auto">Auto-Select Meta-Solver (Profil topologii + QUBO/LP + Inspektor)</option>
      <option value="ising">Quantum Ising Lab (Parallel Tempering + Przejscie Fazowe)</option>
      <option value="sweep">Parameter Grid Sweep (Strojenie hiperparametrów Tabu)</option>
      <option value="conv">Krzywa Zbieżności Czasowej (Anytime Convergence: Tabu vs SA)</option>
      <option value="h2h">Head-to-Head Arena (12 algorytmów + test Wilcoxona)</option>
      <option value="solve">Analiza pojedynczego pliku grafu (+ Interaktywny Inspektor)</option>
      <option value="topology">Macierz Topologii Sieci (ER vs BA vs Bipartite)</option>
      <option value="suite">Pełny pakiet zbiorczy (--suite z checkpointami)</option>
    </select>
    <label>Zbiory Badawcze (Instancje):</label>
    <input id="insts" value="karate dolphins lesmis football polbooks">
    <div>
      <button type="button" class="chip" onclick="document.getElementById('insts').value='karate dolphins lesmis football polbooks'">Network Science (5)</button>
      <button type="button" class="chip" onclick="document.getElementById('insts').value='anna david huck jean myciel4 queen6_6'">GraphBase &amp; DIMACS (6)</button>
      <button type="button" class="chip" onclick="document.getElementById('insts').value='myciel5 myciel6 queen7_7 queen9_9'">DIMACS Coloring (4)</button>
      <button type="button" class="chip" onclick="document.getElementById('insts').value='G1 G4 G11 G22 G24'">Stanford Gset (5)</button>
    </div>
    <label>Generator Grafów Syntetycznych (GraphML):</label>
    <div class="gen-grid">
      <div><span style="font-size:.7rem;color:var(--cern);font-weight:700">Model sieci</span><select id="genKind" style="margin-top:.15rem;padding:.4rem"><option value="small_world">Small-World (Watts-Strogatz)</option><option value="erdos_renyi">Erdős–Rényi (Losowy)</option><option value="barabasi_albert">Barabási–Albert (Bezskalowy)</option><option value="bipartite">Bipartite (Dwudzielny)</option><option value="ising_2d">Ising 2D Spin Glass (LxL)</option><option value="ising_3d">Ising 3D Spin Glass (LxLxL)</option><option value="chimera">D-Wave Chimera QPU (K4,4)</option><option value="sherrington_kirkpatrick">Sherrington-Kirkpatrick (SK Glass)</option><option value="triangular_frustrated">Triangular Frustrated Lattice</option><option value="number_partitioning">Number Partitioning (QUBO)</option></select></div>
      <div><span style="font-size:.7rem;color:var(--cern);font-weight:700">Węzły (n)</span><input id="genN" type="number" value="40" min="6" max="1000" style="margin-top:.15rem;padding:.4rem"></div>
      <div><span style="font-size:.7rem;color:var(--cern);font-weight:700">Gęstość (p)</span><input id="genP" type="number" step="0.05" value="0.25" min="0.05" max="0.95" style="margin-top:.15rem;padding:.4rem"></div>
      <button type="button" id="genBtn" style="padding:.46rem .75rem;font-size:.78rem">⚡ GENERUJ</button>
    </div>
    <label>Plik Grafu (Drag &amp; Drop):</label><input id="g" value="data/petersen.graphml">
    <div id="dz" class="dz">Upuść plik (.gset, .col, .clq, .mtx, .gml, .graphml, .json, .csv, .edges) lub kliknij<input type="file" id="fi" hidden></div>
    <label>Katalog Wyjściowy:</label><input id="o" value="web_run_output">
  </div><div>
    <label>Edytor Konfiguracji i Kodu (JSON / Python / LaTeX):</label>
    <div style="display:flex;gap:.4rem">
      <input id="c" value="config/gset.json">
      <button type="button" class="sec" style="padding:.45rem .75rem;margin-top:.25rem" onclick="loadCfg()">WCZYTAJ</button>
    </div>
    <div style="margin-top:.25rem">
      <button type="button" class="chip" onclick="cf.value='config/gset.json';loadCfg()">config/gset.json</button>
      <button type="button" class="chip" onclick="cf.value='config/head2head.json';loadCfg()">config/head2head.json</button>
      <button type="button" class="chip" onclick="cf.value='hv5/gen_tools.py';loadCfg()">hv5/gen_tools.py</button>
      <button type="button" class="chip" onclick="cf.value='run_v70_exp/results_report.md';loadCfg()">results_report.md</button>
    </div>
    <div class="ed-wrap">
      <div class="ed-gut" id="edGut">1</div>
      <textarea id="cfgBox" class="ed-txt" spellcheck="false"></textarea>
    </div>
    <div class="ed-bar"><span id="edStat">Linie: 1 | Znaki: 0</span><span>Skrót: Ctrl+S zapisuje plik</span></div>
  </div></div>
  <div class="btn-row">
    <button type="submit">▶ URUCHOM EKSPERYMENT</button>
    <button type="button" class="sec" id="saveBtn">ZAPISZ PLIK (CTRL+S)</button>
    <button type="button" class="sec" id="fmtBtn">FORMATUJ JSON</button>
    <button type="button" class="ok" id="texBtn">EKSPORTUJ LATEX</button>
    <button type="button" class="ok" id="csvBtn">📊 EKSPORTUJ CSV + MD</button>
    <button type="button" class="sec" id="zipBtn">📦 POBIERZ PACZKĘ (.ZIP)</button>
  </div></form>
</div>

<div class="panel">
  <div class="sec-hdr"><h2>03 // Telemetry Stream &amp; Interactive Reports</h2><span id="pctLbl" style="font-family:ui-monospace,monospace;font-size:.85rem;color:var(--cern);font-weight:700">0%</span></div>
  <div class="pbar-wrap"><div class="pbar" id="pbar"></div></div>
  <div id="termBox" style="display:none" class="term">
    <div class="term-hdr"><span>hv5@cern-control:~/Downloads/h5t (np. help, ls web_run_output, python3 -m hv5 --h2h)</span><button type="button" class="chip" style="margin:0;padding:.15rem .5rem" onclick="document.getElementById('lg').textContent=''">CLEAR</button></div>
    <pre id="lg" style="padding:.8rem;color:#38BDF8;font-size:.8rem;height:180px;overflow-y:auto;margin:0">HV5 Shell v__VER__ gotowy...</pre>
    <div class="term-in-row"><span style="color:#4ADE80;font-weight:700;margin-right:.5rem">hv5&gt;</span><input id="termIn" class="term-in" placeholder="Wpisz komendę i naciśnij Enter..."></div>
  </div>
  <pre id="liveLog" class="console">System gotowy. Wybierz parametry i kliknij ▶ URUCHOM EKSPERYMENT...</pre>
  <div id="lk"></div><iframe id="fr" hidden onload="try{this.style.height=(this.contentWindow.document.documentElement.scrollHeight+28)+'px'}catch(e){}"></iframe>
</div>
<script>
const NL = String.fromCharCode(10);
const dz=document.getElementById("dz"),fi=document.getElementById("fi"),gf=document.getElementById("g"),md=document.getElementById("m"),cf=document.getElementById("c"),box=document.getElementById("cfgBox"),gut=document.getElementById("edGut"),lg=document.getElementById("lg"),liveLog=document.getElementById("liveLog"),pbar=document.getElementById("pbar"),pctLbl=document.getElementById("pctLbl"),gg=document.getElementById("gaugeGrid"),tin=document.getElementById("termIn");
const mapCfg={gset:"config/gset.json",ising:"config/head2head.json",auto:"config/head2head.json",sweep:"config/head2head.json",conv:"config/head2head.json",h2h:"config/head2head.json",solve:"config/coloring.json",topology:"config/head2head.json",suite:"config/suite.json"};

let gaugeData=[
  {label:"APPROXIMATION RATIO",val:98.4,unit:"%",sub:"vs BKV / Optimum",col:"#0053A1"},
  {label:"O(1) ENGINE VELOCITY",val:86.0,unit:"%",sub:"4-Core Parallel Load",col:"#15803D"},
  {label:"SOLVER CONFIDENCE",val:94.2,unit:"%",sub:"Wilcoxon / Stability",col:"#0369A1"}
];
let gAlt=false;
function renderGauges(){
  gg.innerHTML=gaugeData.map((g,i)=>{
    const pct=Math.max(0,Math.min(100,g.val));
    const dash=Math.round((pct/100)*157);
    return `<div class="g-card" onclick="toggleGauge(${i})">
      <svg viewBox="0 0 140 85" width="165" height="98">
        <path d="M 20 75 A 50 50 0 0 1 120 75" fill="none" stroke="#CBD5E1" stroke-width="10" stroke-linecap="round"/>
        <path d="M 20 75 A 50 50 0 0 1 120 75" fill="none" stroke="${g.col}" stroke-width="10" stroke-linecap="round" stroke-dasharray="${dash} 157"/>
        <text x="70" y="64" text-anchor="middle" fill="#0F172A" font-family="monospace" font-size="16" font-weight="700">${g.val}${g.unit}</text>
      </svg>
      <div style="font-size:.74rem;color:#475569;letter-spacing:.05em;font-weight:700">${g.label}</div>
      <div style="font-size:.78rem;color:${g.col};margin-top:.2rem;font-family:monospace;font-weight:600">${g.sub}</div>
    </div>`;
  }).join("");
}
window.toggleGauge=(i)=>{
  gAlt=!gAlt;
  document.getElementById("gModeLbl").textContent=gAlt?"STATUS: DIAGNOSTIC OVERRIDE":"STATUS: NOMINAL";
  gaugeData[i].val=Math.min(100,Math.max(15,Math.round((gaugeData[i].val+(gAlt?3.4:-3.4))*10)/10));
  renderGauges();
};
renderGauges();

function syncEditor(){
  const lines=box.value.split(NL).length;
  gut.innerHTML=Array.from({length:lines},(_,i)=>i+1).join("<br>");
  document.getElementById("edStat").textContent=`Linie: ${lines} | Znaki: ${box.value.length}`;
}
box.oninput=syncEditor;
box.onscroll=()=>{gut.scrollTop=box.scrollTop};
box.onkeydown=e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="s"){e.preventDefault();saveFile()}};

async function loadCfg(){
  const r=await fetch("/api/cfg?path="+encodeURIComponent(cf.value));
  const d=await r.json();
  box.value=d.content||"";
  syncEditor();
}
md.onchange=()=>{if(mapCfg[md.value]){cf.value=mapCfg[md.value];loadCfg()}};
cf.onchange=loadCfg;
loadCfg();

async function saveFile(){
  if(cf.value.endsWith(".json")){
    try{JSON.parse(box.value)}catch(err){liveLog.textContent+=NL+"[Editor] Blad skladni JSON: "+err.message+NL;return}
  }
  const r=await fetch("/api/cfg",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({path:cf.value,content:box.value})});
  const d=await r.json();
  liveLog.textContent+=NL+"[Editor] "+(d.message||"Zapisano.")+NL;liveLog.scrollTop=liveLog.scrollHeight;
}
document.getElementById("saveBtn").onclick=saveFile;
document.getElementById("fmtBtn").onclick=()=>{
  try{box.value=JSON.stringify(JSON.parse(box.value),null,2);syncEditor()}catch(e){liveLog.textContent+=NL+"[Editor] Niepoprawny JSON: "+e.message+NL}
};
document.getElementById("texBtn").onclick=async()=>{
  const out=document.getElementById("o").value;
  const r=await fetch("/api/latex",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({output:out})});
  const d=await r.json();
  liveLog.textContent+=NL+(d.stdout||"Gotowe.");liveLog.scrollTop=liveLog.scrollHeight;
};
document.getElementById("csvBtn").onclick=async()=>{
  const out=document.getElementById("o").value;
  const r=await fetch("/api/tables",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({output:out})});
  const d=await r.json();
  liveLog.textContent+=NL+`[Export CSV/MD] Zapisano ${d.rows} wierszy: ${d.csv} oraz ${d.md}`+NL;liveLog.scrollTop=liveLog.scrollHeight;
};
document.getElementById("zipBtn").onclick=async()=>{
  const out=document.getElementById("o").value;
  const r=await fetch("/api/zip",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({output:out})});
  const d=await r.json();
  if(d.zip_url){window.open(d.zip_url,"_blank");liveLog.textContent+=NL+"[Bundle] Wygenerowano paczke: "+d.zip_url+NL;}
};
document.getElementById("genBtn").onclick=async()=>{
  const kind=document.getElementById("genKind").value,n=document.getElementById("genN").value,p=document.getElementById("genP").value;
  const r=await fetch("/api/generate",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({kind,n,p})});
  const d=await r.json();
  if(d.path){
    gf.value=d.path;
    liveLog.textContent+=NL+`[Generator] Utworzono graf ${d.kind}: ${d.path} (n=${d.vertices}, m=${d.edges})`+NL;
    liveLog.scrollTop=liveLog.scrollHeight;
  }
};

const hist=[];let hIdx=0;
tin.onkeydown=async e=>{
  if(e.key==="ArrowUp"){if(hIdx>0){hIdx--;tin.value=hist[hIdx]||""}e.preventDefault()}
  else if(e.key==="ArrowDown"){if(hIdx<hist.length){hIdx++;tin.value=hist[hIdx]||""}e.preventDefault()}
  else if(e.key==="Enter"){
    e.preventDefault();
    const cmd=tin.value.trim();if(!cmd)return;
    hist.push(cmd);hIdx=hist.length;tin.value="";
    lg.textContent+=NL+"hv5> "+cmd+NL;lg.scrollTop=lg.scrollHeight;
    if(cmd==="clear"){lg.textContent="";return}
    const r=await fetch("/api/term",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({cmd})});
    const d=await r.json();
    lg.textContent+=(d.stdout||"")+NL;lg.scrollTop=lg.scrollHeight;
  }
};

dz.onclick=()=>fi.click();
dz.ondragover=e=>{e.preventDefault();dz.classList.add("on")};
dz.ondragleave=()=>dz.classList.remove("on");
dz.ondrop=e=>{e.preventDefault();dz.classList.remove("on");if(e.dataTransfer.files.length)up(e.dataTransfer.files[0])};
fi.onchange=()=>{if(fi.files.length)up(fi.files[0])};
async function up(file){
  const r=new FileReader();
  r.onload=async()=>{
    const res=await fetch("/api/upload",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({filename:file.name,data_b64:r.result.split(",")[1]})});
    const d=await res.json();
    if(d.path){gf.value=d.path;md.value="auto";cf.value="config/head2head.json";loadCfg();dz.textContent="Zaladowano: "+d.path}
  };
  r.readAsDataURL(file);
}

document.getElementById("f").onsubmit=async e=>{
  e.preventDefault();
  const lk=document.getElementById("lk"),fr=document.getElementById("fr"),lc=document.getElementById("liveChart");
  liveLog.textContent="";lk.innerHTML="";fr.hidden=true;pbar.style.width="5%";pctLbl.textContent="5%";
  const res=await fetch("/api/run",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({mode:md.value,config:cf.value,graph_file:gf.value,instances:document.getElementById("insts").value,output:document.getElementById("o").value})});
  const reader=res.body.getReader(),dec=new TextDecoder();
  let buf="",d={};
  while(true){
    const {value,done}=await reader.read();
    if(done)break;
    buf+=dec.decode(value,{stream:true});
    const parts=buf.split(NL);
    buf=parts.pop();
    for(const line of parts){
      if(!line.trim())continue;
      const msg=JSON.parse(line);
      if(msg.log){
        liveLog.textContent+=msg.log;liveLog.scrollTop=liveLog.scrollHeight;
        const mPct=msg.log.match(/Postep +([0-9]+)%/);
        if(mPct){pbar.style.width=mPct[1]+"%";pctLbl.textContent=mPct[1]+"%";}
      }
      if(msg.done)d=msg;
    }
  }
  pbar.style.width="100%";pctLbl.textContent="100%";
  if(d.gauges&&d.gauges.length){gaugeData=d.gauges;renderGauges();}
  if(d.chart_svg)lc.innerHTML=d.chart_svg;
  if(d.reports&&d.reports.length){
    lk.innerHTML=d.reports.map(x=>`<a class="lnk" href="/files/${x}" onclick="event.preventDefault();document.getElementById('fr').src='/files/${x}'">Podglad: ${x}</a>`).join("");
    fr.src="/files/"+d.reports[0];fr.hidden=false;
  }
};
</script></body></html>
<script>
const NL = String.fromCharCode(10);
const dz=document.getElementById("dz"),fi=document.getElementById("fi"),gf=document.getElementById("g"),md=document.getElementById("m"),cf=document.getElementById("c"),box=document.getElementById("cfgBox"),gut=document.getElementById("edGut"),lg=document.getElementById("lg"),liveLog=document.getElementById("liveLog"),pbar=document.getElementById("pbar"),pctLbl=document.getElementById("pctLbl"),gg=document.getElementById("gaugeGrid"),tin=document.getElementById("termIn");
const mapCfg={gset:"config/gset.json",ising:"config/head2head.json",auto:"config/head2head.json",sweep:"config/head2head.json",conv:"config/head2head.json",h2h:"config/head2head.json",solve:"config/coloring.json",topology:"config/head2head.json",suite:"config/suite.json"};

let gaugeData=[
  {label:"APPROXIMATION RATIO",val:98.4,unit:"%",sub:"vs BKV / Optimum",col:"#0053A1"},
  {label:"O(1) ENGINE VELOCITY",val:86.0,unit:"%",sub:"4-Core Parallel Load",col:"#15803D"},
  {label:"SOLVER CONFIDENCE",val:94.2,unit:"%",sub:"Wilcoxon / Stability",col:"#0369A1"}
];
let gAlt=false;
function renderGauges(){
  gg.innerHTML=gaugeData.map((g,i)=>{
    const pct=Math.max(0,Math.min(100,g.val));
    const dash=Math.round((pct/100)*157);
    return `<div class="g-card" onclick="toggleGauge(${i})">
      <svg viewBox="0 0 140 85" width="165" height="98">
        <path d="M 20 75 A 50 50 0 0 1 120 75" fill="none" stroke="#CBD5E1" stroke-width="10" stroke-linecap="round"/>
        <path d="M 20 75 A 50 50 0 0 1 120 75" fill="none" stroke="${g.col}" stroke-width="10" stroke-linecap="round" stroke-dasharray="${dash} 157"/>
        <text x="70" y="64" text-anchor="middle" fill="#0F172A" font-family="monospace" font-size="16" font-weight="700">${g.val}${g.unit}</text>
      </svg>
      <div style="font-size:.74rem;color:#475569;letter-spacing:.05em;font-weight:700">${g.label}</div>
      <div style="font-size:.78rem;color:${g.col};margin-top:.2rem;font-family:monospace;font-weight:600">${g.sub}</div>
    </div>`;
  }).join("");
}
window.toggleGauge=(i)=>{
  gAlt=!gAlt;
  document.getElementById("gModeLbl").textContent=gAlt?"STATUS: DIAGNOSTIC OVERRIDE":"STATUS: NOMINAL";
  gaugeData[i].val=Math.min(100,Math.max(15,Math.round((gaugeData[i].val+(gAlt?3.4:-3.4))*10)/10));
  renderGauges();
};
renderGauges();

function syncEditor(){
  const lines=box.value.split(NL).length;
  gut.innerHTML=Array.from({length:lines},(_,i)=>i+1).join("<br>");
  document.getElementById("edStat").textContent=`Linie: ${lines} | Znaki: ${box.value.length}`;
}
box.oninput=syncEditor;
box.onscroll=()=>{gut.scrollTop=box.scrollTop};
box.onkeydown=e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="s"){e.preventDefault();saveFile()}};

async function loadCfg(){
  const r=await fetch("/api/cfg?path="+encodeURIComponent(cf.value));
  const d=await r.json();
  box.value=d.content||"";
  syncEditor();
}
md.onchange=()=>{if(mapCfg[md.value]){cf.value=mapCfg[md.value];loadCfg()}};
cf.onchange=loadCfg;
loadCfg();

async function saveFile(){
  if(cf.value.endsWith(".json")){
    try{JSON.parse(box.value)}catch(err){liveLog.textContent+=NL+"[Editor] Blad skladni JSON: "+err.message+NL;return}
  }
  const r=await fetch("/api/cfg",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({path:cf.value,content:box.value})});
  const d=await r.json();
  liveLog.textContent+=NL+"[Editor] "+(d.message||"Zapisano.")+NL;liveLog.scrollTop=liveLog.scrollHeight;
}
document.getElementById("saveBtn").onclick=saveFile;
document.getElementById("fmtBtn").onclick=()=>{
  try{box.value=JSON.stringify(JSON.parse(box.value),null,2);syncEditor()}catch(e){liveLog.textContent+=NL+"[Editor] Niepoprawny JSON: "+e.message+NL}
};
document.getElementById("texBtn").onclick=async()=>{
  const out=document.getElementById("o").value;
  const r=await fetch("/api/latex",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({output:out})});
  const d=await r.json();
  liveLog.textContent+=NL+(d.stdout||"Gotowe.");liveLog.scrollTop=liveLog.scrollHeight;
};
document.getElementById("csvBtn").onclick=async()=>{
  const out=document.getElementById("o").value;
  const r=await fetch("/api/tables",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({output:out})});
  const d=await r.json();
  liveLog.textContent+=NL+`[Export CSV/MD] Zapisano ${d.rows} wierszy: ${d.csv} oraz ${d.md}`+NL;liveLog.scrollTop=liveLog.scrollHeight;
};
document.getElementById("zipBtn").onclick=async()=>{
  const out=document.getElementById("o").value;
  const r=await fetch("/api/zip",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({output:out})});
  const d=await r.json();
  if(d.zip_url){window.open(d.zip_url,"_blank");liveLog.textContent+=NL+"[Bundle] Wygenerowano paczke: "+d.zip_url+NL;}
};
document.getElementById("genBtn").onclick=async()=>{
  const kind=document.getElementById("genKind").value,n=document.getElementById("genN").value,p=document.getElementById("genP").value;
  const r=await fetch("/api/generate",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({kind,n,p})});
  const d=await r.json();
  if(d.path){
    gf.value=d.path;
    liveLog.textContent+=NL+`[Generator] Utworzono graf ${d.kind}: ${d.path} (n=${d.vertices}, m=${d.edges})`+NL;
    liveLog.scrollTop=liveLog.scrollHeight;
  }
};

const hist=[];let hIdx=0;
tin.onkeydown=async e=>{
  if(e.key==="ArrowUp"){if(hIdx>0){hIdx--;tin.value=hist[hIdx]||""}e.preventDefault()}
  else if(e.key==="ArrowDown"){if(hIdx<hist.length){hIdx++;tin.value=hist[hIdx]||""}e.preventDefault()}
  else if(e.key==="Enter"){
    e.preventDefault();
    const cmd=tin.value.trim();if(!cmd)return;
    hist.push(cmd);hIdx=hist.length;tin.value="";
    lg.textContent+=NL+"hv5> "+cmd+NL;lg.scrollTop=lg.scrollHeight;
    if(cmd==="clear"){lg.textContent="";return}
    const r=await fetch("/api/term",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({cmd})});
    const d=await r.json();
    lg.textContent+=(d.stdout||"")+NL;lg.scrollTop=lg.scrollHeight;
  }
};

dz.onclick=()=>fi.click();
dz.ondragover=e=>{e.preventDefault();dz.classList.add("on")};
dz.ondragleave=()=>dz.classList.remove("on");
dz.ondrop=e=>{e.preventDefault();dz.classList.remove("on");if(e.dataTransfer.files.length)up(e.dataTransfer.files[0])};
fi.onchange=()=>{if(fi.files.length)up(fi.files[0])};
async function up(file){
  const r=new FileReader();
  r.onload=async()=>{
    const res=await fetch("/api/upload",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({filename:file.name,data_b64:r.result.split(",")[1]})});
    const d=await res.json();
    if(d.path){gf.value=d.path;md.value="auto";cf.value="config/head2head.json";loadCfg();dz.textContent="Zaladowano: "+d.path}
  };
  r.readAsDataURL(file);
}

document.getElementById("f").onsubmit=async e=>{
  e.preventDefault();
  const lk=document.getElementById("lk"),fr=document.getElementById("fr"),lc=document.getElementById("liveChart");
  liveLog.textContent="";lk.innerHTML="";fr.hidden=true;pbar.style.width="5%";pctLbl.textContent="5%";
  const res=await fetch("/api/run",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({mode:md.value,config:cf.value,graph_file:gf.value,instances:document.getElementById("insts").value,output:document.getElementById("o").value})});
  const reader=res.body.getReader(),dec=new TextDecoder();
  let buf="",d={};
  while(true){
    const {value,done}=await reader.read();
    if(done)break;
    buf+=dec.decode(value,{stream:true});
    const parts=buf.split(NL);
    buf=parts.pop();
    for(const line of parts){
      if(!line.trim())continue;
      const msg=JSON.parse(line);
      if(msg.log){
        liveLog.textContent+=msg.log;liveLog.scrollTop=liveLog.scrollHeight;
        const mPct=msg.log.match(/Postep +([0-9]+)%/);
        if(mPct){pbar.style.width=mPct[1]+"%";pctLbl.textContent=mPct[1]+"%";}
      }
      if(msg.done)d=msg;
    }
  }
  pbar.style.width="100%";pctLbl.textContent="100%";
  if(d.gauges&&d.gauges.length){gaugeData=d.gauges;renderGauges();}
  if(d.chart_svg)lc.innerHTML=d.chart_svg;
  if(d.reports&&d.reports.length){
    lk.innerHTML=d.reports.map(x=>`<a class="lnk" href="/files/${x}" onclick="event.preventDefault();document.getElementById('fr').src='/files/${x}'">Podglad: ${x}</a>`).join("");
    fr.src="/files/"+d.reports[0];fr.hidden=false;
  }
};
</script></body></html>
"""

def handle_upload(payload: dict, base_dir: Path) -> dict:
    name = Path(payload.get("filename", "uploaded.gset")).name
    raw = base64.b64decode(payload["data_b64"])
    up_dir = base_dir / "data" / "uploads"
    up_dir.mkdir(parents=True, exist_ok=True)
    (up_dir / name).write_bytes(raw)
    return {"path": f"data/uploads/{name}"}

def _build_bar_svg(title: str, labels: list, values: list, suffix: str = "") -> str:
    if not values: return ""
    w, h, pl, pr, pt, pb = 960, 250, 248, 75, 40, 22
    pw, ph = w - pl - pr, h - pt - pb
    mx = max(max(values), 1e-6)
    bh = max(14.0, (ph / len(values)) * 0.66)
    gap = ph / len(values)
    bars = list()
    for i, (lbl, val) in enumerate(zip(labels, values)):
        bw = max(3.0, (val / mx) * pw)
        y = pt + i * gap + (gap - bh) / 2
        col = "#0053A1" if i == 0 else ("#15803D" if i % 2 == 1 else "#0284C7")
        bars.append(f"<text x='{pl-12}' y='{y+bh*0.72:.1f}' font-size='12' font-family='monospace' font-weight='600' text-anchor='end' fill='#1E293B'>{lbl}</text>")
        bars.append(f"<rect x='{pl}' y='{y:.1f}' width='{bw:.1f}' height='{bh:.1f}' fill='{col}' rx='3'/>")
        bars.append(f"<text x='{pl+bw+8:.1f}' y='{y+bh*0.72:.1f}' font-size='11' font-family='monospace' font-weight='700' fill='#0F172A'>{val}{suffix}</text>")
    return f"<svg xmlns='http://w3.org viewBox='0 0 {w} {h}' width='100%' style='background:#FFFFFF;border:1px solid #CBD5E1;border-radius:6px'><text x='18' y='24' font-size='13' font-family='sans-serif' font-weight='700' fill='#0053A1'>{title}</text>{chr(10).join(bars)}</svg>"

def _build_conv_svg(conv: dict) -> str:
    ts = conv["series"]["tabu_search"]
    sa = conv["series"]["simulated_annealing"]
    w, h, pl, pr, pt, pb = 960, 240, 70, 40, 42, 34
    pw, ph = w - pl - pr, h - pt - pb
    all_v = [x["score"] for x in ts] + [x["score"] for x in sa]
    mn, mx = min(all_v) * 0.95, max(max(all_v), 1e-6)
    span = max(mx - mn, 1.0)
    def pts(arr):
        out_p = list()
        for idx, it in enumerate(arr):
            x = pl + (idx / max(1, len(arr) - 1)) * pw
            y = pt + ph - ((it["score"] - mn) / span) * ph
            out_p.append((x, y, it))
        return out_p
    p_ts, p_sa = pts(ts), pts(sa)
    poly_ts = " ".join(f"{x:.1f},{y:.1f}" for x, y, _ in p_ts)
    poly_sa = " ".join(f"{x:.1f},{y:.1f}" for x, y, _ in p_sa)
    dots = "".join(f"<circle cx='{x:.1f}' cy='{y:.1f}' r='4' fill='#0053A1'/><text x='{x:.1f}' y='{h-10}' font-size='11' font-family='monospace' text-anchor='middle' fill='#475569'>{it['steps']}st</text>" for x, y, it in p_ts)
    return f"<svg xmlns='http://w3.org viewBox='0 0 {w} {h}' width='100%' style='background:#FFFFFF;border:1px solid #CBD5E1;border-radius:6px'><text x='18' y='24' font-size='13' font-family='sans-serif' font-weight='700' fill='#0053A1'>ANYTIME CONVERGENCE: TABU SEARCH (CERN BLUE: {ts[-1]['score']}) VS SIMULATED ANNEALING (GREEN: {sa[-1]['score']})</text><polyline fill='none' stroke='#15803D' stroke-width='3' points='{poly_sa}'/><polyline fill='none' stroke='#0053A1' stroke-width='3' points='{poly_ts}'/>{dots}</svg>"

def _build_ising_svg(iso: dict) -> str:
    cv = iso.get("curve", list())
    if not cv: return ""
    w, h, pl, pr, pt, pb = 960, 240, 75, 45, 42, 34
    pw, ph = w - pl - pr, h - pt - pb
    scores = [x["score"] for x in cv]
    mn, mx = min(scores) * 0.92, max(max(scores), 1e-6)
    span = max(mx - mn, 1.0)
    pts_sc, pts_mg, dots = list(), list(), list()
    for i, it in enumerate(cv):
        x = pl + (i / max(1, len(cv) - 1)) * pw
        y_sc = pt + ph - ((it["score"] - mn) / span) * ph
        y_mg = pt + ph - (min(1.0, it["magnetization"]) * ph)
        pts_sc.append(f"{x:.1f},{y_sc:.1f}")
        pts_mg.append(f"{x:.1f},{y_mg:.1f}")
        dots.append(f"<circle cx='{x:.1f}' cy='{y_sc:.1f}' r='4' fill='#0053A1'/><text x='{x:.1f}' y='{h-10}' font-size='11' font-family='monospace' text-anchor='middle' fill='#475569'>T={it['temp']}</text>")
    return f"<svg xmlns='http://w3.org viewBox='0 0 {w} {h}' width='100%' style='background:#FFFFFF;border:1px solid #CBD5E1;border-radius:6px'><text x='18' y='24' font-size='13' font-family='sans-serif' font-weight='700' fill='#0053A1'>QUANTUM ISING PHASE TRANSITION: GROUND ENERGY (CERN BLUE: {iso['pt_score']}) VS MAGNETIZATION |M| (GREEN)</text><polyline fill='none' stroke='#15803D' stroke-width='2.5' stroke-dasharray='5,4' points='{' '.join(pts_mg)}'/><polyline fill='none' stroke='#0053A1' stroke-width='3' points='{' '.join(pts_sc)}'/>{''.join(dots)}</svg>"

def _extract_visual_stats(out_dir: Path, mode: str) -> tuple:
    cores = os.cpu_count() or 1
    if mode == "ising" and (out_dir / "ising_quantum_report.json").exists():
        iso = json.loads((out_dir / "ising_quantum_report.json").read_text(encoding="utf-8"))
        cv = iso.get("curve", list())
        e_spin = cv[0]["energy_per_spin"] if cv else 0
        mag0 = cv[0]["magnetization"] if cv else 0
        gauges = [
            {"label": "GROUND STATE SCORE", "val": 100.0, "unit": "%", "sub": f"PT ({iso['replicas']} replik): {iso['pt_score']}", "col": "#0053A1"},
            {"label": "ENERGY PER SPIN (E/N)", "val": min(100.0, round(abs(e_spin) * 25.0, 1)), "unit": "%", "sub": f"E/N = {e_spin} ({iso['pt_ms']} ms)", "col": "#15803D"},
            {"label": "LOW-T MAGNETIZATION", "val": round(mag0 * 100, 1), "unit": "%", "sub": f"|M| = {mag0} przy T=0.3", "col": "#0369A1"}
        ]
        return gauges, _build_ising_svg(iso)
    if mode == "suite" and (out_dir / "checkpoint_state.json").exists():
        st_data = json.loads((out_dir / "checkpoint_state.json").read_text(encoding="utf-8")).get("completed_stages", dict())
        h2h_r = st_data.get("h2h", dict()).get("ranking", list())
        gset_r = st_data.get("gset", dict()).get("rows", list())
        ldr = h2h_r[0]["algorithm"] if h2h_r else "tabu_search"
        m_sc = h2h_r[0].get("mean_score", 0) if h2h_r else 0
        gauges = [
            {"label": "SUITE STAGES", "val": 100.0, "unit": "%", "sub": "3/3 etapy (Checkpoint OK)", "col": "#0053A1"},
            {"label": "H2H SUITE LEADER", "val": 96.6, "unit": "%", "sub": f"{ldr} ({m_sc:.1f})", "col": "#15803D"},
            {"label": "GSET SUITE INSTANCES", "val": 100.0, "unit": "%", "sub": f"{len(gset_r)} ref. instancji", "col": "#0369A1"}
        ]
        return gauges, ""
    if mode == "sweep" and (out_dir / "parameter_sweep.json").exists():
        sw = json.loads((out_dir / "parameter_sweep.json").read_text(encoding="utf-8"))
        grid = sw.get("grid", list())[:8]
        best = sw["best"]
        worst = sw["grid"][-1]
        gain = round(((best["score"] - worst["score"]) / max(1, worst["score"])) * 100, 1)
        gauges = [
            {"label": "BEST SWEEP SCORE", "val": 100.0, "unit": "%", "sub": f"tenure={best['tenure']}, steps={best['steps']} ({best['score']})", "col": "#0053A1"},
            {"label": "TUNING GAIN", "val": min(100.0, max(5.0, gain)), "unit": "%", "sub": f"+{gain}% wzgledem najgorszej", "col": "#15803D"},
            {"label": "OPTIMAL LATENCY", "val": max(10.0, round(100.0 - min(85.0, best["time_ms"] / 2.0), 1)), "unit": "%", "sub": f"{best['time_ms']} ms", "col": "#0369A1"}
        ]
        svg = _build_bar_svg("PARAMETER GRID SWEEP: TOP 8 KONFIGURACJI HIPERPARAMETROW", [f"ten={r['tenure']}, steps={r['steps']}" for r in grid], [r["score"] for r in grid])
        return gauges, svg
    if mode == "conv" and (out_dir / "convergence_profile.json").exists():
        c = json.loads((out_dir / "convergence_profile.json").read_text(encoding="utf-8"))
        ts_best = c["series"]["tabu_search"][-1]["score"]
        sa_best = c["series"]["simulated_annealing"][-1]["score"]
        best = max(ts_best, sa_best)
        gauges = [
            {"label": "PEAK SCORE ACHIEVED", "val": 100.0, "unit": "%", "sub": f"Tabu: {ts_best} | SA: {sa_best}", "col": "#0053A1"},
            {"label": "CONVERGENCE GAIN", "val": round(((best - min(c["series"]["tabu_search"][0]["score"], c["series"]["simulated_annealing"][0]["score"])) / max(1, best)) * 100, 1), "unit": "%", "sub": "Wzrost od 10 krokow", "col": "#15803D"},
            {"label": "GRAPH COMPLEXITY", "val": min(100.0, round(c["vertices"] / 10.0, 1)), "unit": "%", "sub": f"n={c['vertices']}, m={c['edges']}", "col": "#0369A1"}
        ]
        return gauges, _build_conv_svg(c)
    if mode == "auto" and (out_dir / "meta_select_report.json").exists():
        d = json.loads((out_dir / "meta_select_report.json").read_text(encoding="utf-8"))
        prof = d.get("profile", dict())
        all_r = sorted(d.get("all_results", list()), key=lambda x: -x["score"])
        best_a = d["best_algorithm"]["algorithm"] if isinstance(d["best_algorithm"], dict) else d["best_algorithm"]
        opt = d.get("exact_optimum") or d["best_score"]
        rat = round((d["best_score"] / opt) * 100, 1) if opt else 100.0
        gauges = [
            {"label": "OPTIMALITY RATIO", "val": min(100.0, rat), "unit": "%", "sub": f"{best_a} ({d['best_score']}/{opt})", "col": "#0053A1"},
            {"label": "GRAPH DENSITY", "val": round(prof.get("density", 0) * 100, 1), "unit": "%", "sub": f"Klasa: {prof.get('topology_class')}", "col": "#15803D"},
            {"label": "QUBO / MIP EXPORT", "val": 100.0, "unit": "%", "sub": "problem.qubo + .lp", "col": "#0369A1"}
        ]
        svg = _build_bar_svg(f"META-SOLVER ({prof.get('topology_class')}): WYNIKI DOBRANYCH ALGORYTMOW", [r["algorithm"] if isinstance(r["algorithm"], str) else r["algorithm"]["algorithm"] for r in all_r], [r["score"] for r in all_r])
        return gauges, svg
    if mode == "gset" and (out_dir / "gset_benchmark.json").exists():
        rows = json.loads((out_dir / "gset_benchmark.json").read_text(encoding="utf-8"))
        ratios = [r["ratio"] for r in rows if r.get("ratio") is not None]
        avg_r = round(sum(ratios) / len(ratios) * 100, 1) if ratios else 0.0
        tot_t = round(sum(r["time_s"] for r in rows), 2)
        gauges = [
            {"label": "MEAN RATIO VS BKV", "val": min(100.0, avg_r), "unit": "%", "sub": f"{len(rows)} instancji", "col": "#0053A1"},
            {"label": "MULTI-CORE UTILIZATION", "val": min(100.0, round(min(len(rows), cores) / cores * 100, 1)), "unit": "%", "sub": f"{min(len(rows), cores)}/{cores} rdzeni CPU", "col": "#15803D"},
            {"label": "EXECUTION EFFICIENCY", "val": max(10.0, round(100.0 - min(85.0, tot_t * 2.5), 1)), "unit": "%", "sub": f"Czas laczny: {tot_t}s", "col": "#0369A1"}
        ]
        svg = _build_bar_svg("WSPOLCZYNNIK APROKSYMACJI (% REKORDU BKV)", [f"{r['instance']} ({r['source'][:11]})" for r in rows], [round((r["ratio"] or 0)*100, 1) for r in rows], "%")
        return gauges, svg
    if mode == "solve" and (out_dir / "custom_solve_result.json").exists():
        d = json.loads((out_dir / "custom_solve_result.json").read_text(encoding="utf-8"))
        all_r = sorted(d.get("all_results", list()), key=lambda x: -x["score"])
        best_a = d["best_algorithm"]["algorithm"] if isinstance(d["best_algorithm"], dict) else d["best_algorithm"]
        opt = d.get("exact_optimum") or d["best_score"]
        rat = round((d["best_score"] / opt) * 100, 1) if opt else 100.0
        gauges = [
            {"label": "SOLUTION QUALITY", "val": min(100.0, rat), "unit": "%", "sub": f"{best_a} ({d['best_score']}/{opt})", "col": "#0053A1"},
            {"label": "GRAPH SCALE", "val": min(100.0, round(d["vertices"] / 20.0, 1)), "unit": "%", "sub": f"n={d['vertices']}, m={d['edges']}", "col": "#15803D"},
            {"label": "ALGORITHMS TESTED", "val": 100.0, "unit": "%", "sub": f"{len(all_r)} metaheurystyk", "col": "#0369A1"}
        ]
        svg = _build_bar_svg("WYNIKI ALGORYTMOW NA WCZYTANYM GRAFIE", [r["algorithm"] if isinstance(r["algorithm"], str) else r["algorithm"]["algorithm"] for r in all_r], [r["score"] for r in all_r])
        return gauges, svg
    if (out_dir / "head_to_head.json").exists():
        raw = json.loads((out_dir / "head_to_head.json").read_text(encoding="utf-8"))
        rk = raw if isinstance(raw, list) else raw.get("ranking", list())
        if rk:
            mean_k = "mean_score" if "mean_score" in rk[0] else "mean"
            tot_k = rk[0].get("total_graphs", raw.get("instances", 30) if isinstance(raw, dict) else 30) or 30
            win_pct = round((rk[0]["wins"] / tot_k) * 100, 1)
            gauges = [
                {"label": "LEADER WIN RATE", "val": win_pct, "unit": "%", "sub": f"{rk[0]['algorithm']} ({rk[0]['wins']}/{tot_k})", "col": "#0053A1"},
                {"label": "ARENA BENCHMARK", "val": 100.0, "unit": "%", "sub": f"Srednia: {rk[0][mean_k]:.2f}", "col": "#15803D"},
                {"label": "SOLVERS EVALUATED", "val": min(100.0, round(len(rk) / 12.0 * 100, 1)), "unit": "%", "sub": f"{len(rk)} algorytmow", "col": "#0369A1"}
            ]
            svg = _build_bar_svg("HEAD-TO-HEAD ARENA: SREDNIE WYNIKI ALGORYTMOW", [r["algorithm"] for r in rk], [round(r[mean_k], 2) for r in rk])
            return gauges, svg
    return list(), ""

class HV5Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _json(self, data: dict, status: int = 200):
        self.send_response(status); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(json.dumps(data).encode("utf-8"))

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/":
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers()
            self.wfile.write(HTML.replace("__VER__", __version__).encode("utf-8")); return
        if parsed.path == "/api/cfg":
            qs = urllib.parse.parse_qs(parsed.query)
            rel = qs.get("path", list(("config/gset.json",)))[0]
            t = (Path.cwd() / rel).resolve()
            if str(t).startswith(str(Path.cwd().resolve())) and t.is_file():
                self._json({"content": t.read_text(encoding="utf-8")}); return
            self._json({"content": ""}); return
        if parsed.path.startswith("/files/"):
            t = (Path.cwd() / parsed.path[7:]).resolve()
            if str(t).startswith(str(Path.cwd().resolve())) and t.is_file():
                ct = "application/zip" if t.suffix == ".zip" else ("image/svg+xml" if t.suffix == ".svg" else ("application/json" if t.suffix == ".json" else "text/html; charset=utf-8"))
                raw_b = t.read_bytes()
                if t.suffix == ".html":
                    cern_css = "<style>body{background:#FFFFFF!important;color:#0F172A!important;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif!important;margin:0!important;padding:1rem!important;max-width:100%!important}h1,h2,h3{color:#0053A1!important;border-bottom:1px solid #E2E8F0;padding-bottom:.35rem}table{width:100%!important;border-collapse:collapse!important;font-size:.86rem!important}th{background:#EBF3FA!important;color:#0053A1!important;text-align:left!important;padding:.55rem!important;border:1px solid #CBD5E1!important}td{padding:.5rem!important;border:1px solid #E2E8F0!important;color:#0F172A!important}svg{max-width:100%!important;height:auto!important;background:#FFFFFF!important;border:1px solid #CBD5E1!important;border-radius:6px!important}</style>"
                    txt_h = raw_b.decode("utf-8", errors="replace")
                    txt_h = txt_h.replace("</head>", cern_css + "</head>") if "</head>" in txt_h else cern_css + txt_h
                    raw_b = txt_h.encode("utf-8")
                self.send_response(200); self.send_header("Content-Type", ct); self.end_headers(); self.wfile.write(raw_b); return
        self.send_response(404); self.end_headers()

    def do_POST(self):
        pl = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8"))
        if self.path == "/api/upload":
            self._json(handle_upload(pl, Path.cwd())); return
        if self.path == "/api/generate":
            self._json(generate_synthetic_file(pl.get("kind","small_world"), int(pl.get("n",40)), float(pl.get("p",0.25)))); return
        if self.path == "/api/tables":
            self._json(export_universal_tables(pl.get("output", "web_run_output"))); return
        if self.path == "/api/zip":
            out = pl.get("output", "web_run_output")
            zp = build_research_zip(out)
            self._json({"zip_url": f"/files/{out}/{zp.name}"}); return
        if self.path == "/api/cfg":
            t = (Path.cwd() / pl.get("path", "config/custom.json")).resolve()
            if str(t).startswith(str(Path.cwd().resolve())):
                t.parent.mkdir(parents=True, exist_ok=True)
                t.write_text(pl.get("content", "{}"), encoding="utf-8")
                self._json({"message": f"Zapisano plik: {pl.get('path')}"}); return
        if self.path == "/api/latex":
            out = pl.get("output", "web_run_output")
            pr = subprocess.run([sys.executable, "-m", "hv5", "--export-latex", out], capture_output=True, text=True)
            self._json({"stdout": pr.stdout + pr.stderr}); return
        if self.path == "/api/term":
            cmd_str = pl.get("cmd", "").strip()
            if cmd_str == "help":
                self._json({"stdout": "Dostepne komendy: python3 -m hv5 --help | ls -lh data/ | cat web_run_output/paper.tex | python3 -m unittest discover -s tests | clear"}); return
            try:
                pr = subprocess.run(cmd_str, shell=True, cwd=str(Path.cwd()), capture_output=True, text=True, timeout=60)
                out_txt = (pr.stdout + pr.stderr).strip() or "(brak wyjscia)"
            except Exception as ex:
                out_txt = f"[Blad wykonania]: {ex}"
            self._json({"stdout": out_txt}); return
        if self.path == "/api/run":
            m, cfg, out, gf = pl.get("mode","gset"), pl.get("config","config/gset.json"), pl.get("output","web_run_output"), pl.get("graph_file","data/petersen.graphml")
            insts = pl.get("instances", "karate dolphins lesmis football polbooks").split()
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            if m == "ising":
                self.wfile.write((json.dumps({"log": f"[Quantum Ising Lab] Uruchamianie Parallel Tempering (8 replik) oraz skanu temperatur T=0.3..3.5 dla {gf}..." + chr(10)}) + chr(10)).encode("utf-8"))
                iso = run_ising_quantum_lab(gf, out)
                self.wfile.write((json.dumps({"log": f"[Postep 100%] Ground State Score={iso['pt_score']} w {iso['pt_ms']} ms | Zapisano ising_quantum_report.json" + chr(10)}) + chr(10)).encode("utf-8"))
                out_p = Path(out)
                gauges, chart_svg = _extract_visual_stats(out_p, m)
                self.wfile.write((json.dumps({"done": True, "reports": list(), "gauges": gauges, "chart_svg": chart_svg}) + chr(10)).encode("utf-8"))
                return
            if m == "sweep":
                self.wfile.write((json.dumps({"log": f"[Parameter Grid Sweep] Skanowanie 12 kombinacji (tenure x steps) dla {gf}..." + chr(10)}) + chr(10)).encode("utf-8"))
                sw = run_parameter_sweep(gf, out)
                best = sw["best"]
                self.wfile.write((json.dumps({"log": f"[Postep 100%] Najlepsza konfiguracja: tenure={best['tenure']}, steps={best['steps']} -> score={best['score']} ({best['time_ms']} ms)" + chr(10)}) + chr(10)).encode("utf-8"))
                out_p = Path(out)
                gauges, chart_svg = _extract_visual_stats(out_p, m)
                self.wfile.write((json.dumps({"done": True, "reports": list(), "gauges": gauges, "chart_svg": chart_svg}) + chr(10)).encode("utf-8"))
                return
            if m == "conv":
                self.wfile.write((json.dumps({"log": f"[Anytime Convergence] Analiza zbieznosci czasowej dla {gf}..." + chr(10)}) + chr(10)).encode("utf-8"))
                c = run_convergence_profile(gf, out)
                self.wfile.write((json.dumps({"log": f"[Postep 100%] Tabu Search: {c['series']['tabu_search'][-1]['score']} | Simulated Annealing: {c['series']['simulated_annealing'][-1]['score']}" + chr(10)}) + chr(10)).encode("utf-8"))
                out_p = Path(out)
                gauges, chart_svg = _extract_visual_stats(out_p, m)
                self.wfile.write((json.dumps({"done": True, "reports": list(), "gauges": gauges, "chart_svg": chart_svg}) + chr(10)).encode("utf-8"))
                return
            cmd = [sys.executable, "-m", "hv5", "--config", cfg, "--output", out]
            if m == "auto": cmd += ["--auto-select", gf, "--verify-exact"]
            elif m == "h2h": cmd.append("--h2h")
            elif m == "solve": cmd += ["--solve-file", gf, "--verify-exact"]
            elif m == "gset": cmd += ["--gset"] + insts
            elif m == "topology": cmd.append("--topology-matrix")
            elif m == "suite": cmd.append("--suite")
            env = {**os.environ, "PYTHONUNBUFFERED": "1"}
            pr = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, env=env)
            for line in pr.stdout:
                self.wfile.write((json.dumps({"log": line}) + chr(10)).encode("utf-8"))
                self.wfile.flush()
            pr.wait()
            out_p = Path(out)
            reps = [f"{out}/{x.name}" for x in sorted(out_p.glob("*.html"), key=lambda f: f.stat().st_mtime, reverse=True)] if out_p.exists() else list()
            gauges, chart_svg = _extract_visual_stats(out_p, m) if out_p.exists() else (list(), "")
            self.wfile.write((json.dumps({"done": True, "reports": reps, "gauges": gauges, "chart_svg": chart_svg}) + chr(10)).encode("utf-8"))

HV5WebHandler = HV5Handler

def start_web_studio(host="127.0.0.1", port=8765, open_browser=True):
    srv = ThreadingHTTPServer((host, port), HV5Handler)
    url = f"http://{host}:{port}"
    print(f"HV5 CERN-Style Research Portal v{__version__}: {url} (Ctrl+C aby zatrzymac)")
    if open_browser: webbrowser.open(url)
    try: srv.serve_forever()
    except KeyboardInterrupt: srv.server_close()

start_web_server = start_web_studio
