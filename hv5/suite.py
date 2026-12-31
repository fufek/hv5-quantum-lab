import html
import json
from pathlib import Path
import time
from . import __version__
from .research import execute
from .head2head import run_head_to_head
from .gset import run_gset_benchmark

def run_checkpointed_suite(cfg: dict, output_dir: str, resume: bool = True) -> dict:
    """Wykonuje wieloetapowy pakiet eksperymentow z zapisem checkpointow i generuje pojedynczy raport zbiorczy HTML."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    ckpt_path = out / "checkpoint_state.json"

    state = {"version": __version__, "completed_stages": {}}
    if resume and ckpt_path.exists():
        state = json.loads(ckpt_path.read_text(encoding="utf-8"))
        print(f"  [Checkpoint] Wznowiono stan z {ckpt_path} (ukonczone etapy: {list(state['completed_stages'].keys())})")

    def save_ckpt():
        ckpt_path.write_text(json.dumps(state, indent=2) + chr(10), encoding="utf-8")

    # Etap 1: Strojenie adaptacyjne
    if "adaptive" not in state["completed_stages"]:
        t0 = time.perf_counter()
        res_ad = execute(cfg["adaptive_cfg"], str(out / "stage1_adaptive"))
        res_ad["elapsed_s"] = round(time.perf_counter() - t0, 3)
        state["completed_stages"]["adaptive"] = res_ad
        save_ckpt()
        print(f"  [Etap 1/3] Adaptive Search ukonczony ({res_ad['elapsed_s']}s) -> zapisano checkpoint.")
    else:
        print("  [Etap 1/3] Adaptive Search wczytany z checkpointu.")

    # Etap 2: Pojedynek Head-to-Head wszystkich 10 algorytmow
    if "h2h" not in state["completed_stages"]:
        t0 = time.perf_counter()
        res_h2h = run_head_to_head(cfg["h2h_cfg"], str(out / "stage2_h2h"))
        state["completed_stages"]["h2h"] = {
            "elapsed_s": round(time.perf_counter() - t0, 3),
            "ranking": res_h2h,
        }
        save_ckpt()
        print(f"  [Etap 2/3] Head-to-Head (10 algorytmow) ukonczony ({state['completed_stages']['h2h']['elapsed_s']}s) -> zapisano checkpoint.")
    else:
        print("  [Etap 2/3] Head-to-Head wczytany z checkpointu.")

    # Etap 3: Benchmark Stanford Gset
    if "gset" not in state["completed_stages"]:
        t0 = time.perf_counter()
        res_gset = run_gset_benchmark(cfg["gset_instances"], cfg["gset_cfg"], str(out / "stage3_gset"))
        state["completed_stages"]["gset"] = {
            "elapsed_s": round(time.perf_counter() - t0, 3),
            "rows": res_gset,
        }
        save_ckpt()
        print(f"  [Etap 3/3] Stanford Gset ukonczony ({state['completed_stages']['gset']['elapsed_s']}s) -> zapisano checkpoint.")
    else:
        print("  [Etap 3/3] Stanford Gset wczytany z checkpointu.")

    _write_master_single_html(out, state)
    return state

def _write_master_single_html(out: Path, state: dict) -> None:
    """Generuje pojedynczy, autonomiczny raport zbiorczy laczacy wszystkie etapy w jednym pliku HTML."""
    ad = state["completed_stages"]["adaptive"]
    h2h_rows = state["completed_stages"]["h2h"]["ranking"]
    gset_rows = state["completed_stages"]["gset"]["rows"]

    # Wykres SVG rankingu H2H (10 algorytmow)
    w, h = 820, 310
    pl, pr, pt, pb = 175, 45, 35, 30
    pw, ph = w - pl - pr, h - pt - pb
    max_s = max((r["mean_score"] for r in h2h_rows), default=1.0)
    min_s = min((r["mean_score"] for r in h2h_rows), default=0.0) * 0.92
    if max_s <= min_s:
        max_s = min_s + 1.0
    row_h = ph / max(1, len(h2h_rows))
    bars = []
    for i, r in enumerate(h2h_rows):
        bw = ((r["mean_score"] - min_s) / (max_s - min_s)) * pw
        by = pt + i * row_h + row_h * 0.15
        bh = row_h * 0.7
        col = "#16a34a" if i == 0 else ("#2563eb" if i < 3 else "#64748b")
        bars.append(f"<text x='{pl - 8}' y='{by + bh*0.72:.1f}' font-size='11.5' text-anchor='end' fill='#1e293b'>#{r['rank']} {html.escape(r['algorithm'])}</text>")
        bars.append(f"<rect x='{pl}' y='{by:.1f}' width='{max(2.0, bw):.1f}' height='{bh:.1f}' fill='{col}' rx='3'/>")
        bars.append(f"<text x='{pl + bw + 6:.1f}' y='{by + bh*0.72:.1f}' font-size='11' fill='#0f172a'>{r['mean_score']:.2f} ({r['time_ms']:.0f}ms)</text>")

    h2h_svg = (
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w} {h}' width='100%' style='max-width:{w}px;background:#0f172a;color:#e2e8f0;border:1px solid rgba(56,189,248,0.28);border:1px solid #e2e8f2;border-radius:8px;font-family:sans-serif'>"
        f"<text x='{pl}' y='22' font-size='13.5' font-weight='700' fill='#0f172a'>Ranking Head-to-Head wszystkich 10 algorytmow (Mean Score + Czas)</text>"
        f"{''.join(bars)}</svg>"
    )

    h2h_trs = "".join(
        f"<tr><td><b>#{r['rank']}</b></td><td><code>{html.escape(r['algorithm'])}</code></td>"
        f"<td><b>{r['mean_score']:.3f}</b> (±{r['std_score']:.2f})</td><td>{r['wins']}/{r['total_graphs']}</td>"
        f"<td>{'LEADER' if r['rank'] == 1 else 'p=' + format(r['p_vs_leader'], '.4f')}</td><td>{r['time_ms']:.1f} ms</td></tr>"
        for r in h2h_rows
    )

    gset_trs = "".join(
        f"<tr><td><b>{r['instance']}</b></td><td>{r['vertices']}</td><td>{r['edges']}</td>"
        f"<td><code>{html.escape(r['best_algorithm'])}</code></td><td><b>{r['hv5_score']}</b></td>"
        f"<td>{r['best_known_value'] or '-'}</td><td><b>{r['ratio_to_bkv'] or '-'}</b></td><td>{r['time_s']}s</td></tr>"
        for r in gset_rows
    )

    doc = (
        "<!DOCTYPE html><html lang='pl'><head><meta charset='utf-8'><title>HV5 Master Research Report v1.4.0</title>"
        "<style>body{font-family:sans-serif;max-width:980px;margin:2rem auto;padding:0 1rem;background:#050811;color:#e2e8f0;color:#1e293b}"
        ".card{background:#0f172a;color:#e2e8f0;border:1px solid rgba(56,189,248,0.28);border:1px solid #e2e8f2;border-radius:10px;padding:1.25rem 1.5rem;margin-bottom:1.5rem}"
        ".grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:1rem}"
        ".m{background:#f1f5f9;padding:.85rem;border-radius:8px}.m span{display:block;font-size:.8rem;color:#64748b}.m strong{font-size:1.2rem}"
        "table{width:100%;border-collapse:collapse;font-size:.9rem;margin-top:.75rem}th,td{text-align:left;padding:.55rem;border-bottom:1px solid #e2e8f2}th{background:#f1f5f9}"
        "code{background:#f1f5f9;padding:.15rem .4rem;border-radius:4px}</style></head><body>"
        f"<div class='card'><h1>HV5 Research Engine — Zbiorczy Raport Badawczy (v{state['version']})</h1>"
        "<p>Autonomiczny raport pojedynczego pliku laczacy strojenie adaptacyjne, pojedynek 10 metaheurystyk oraz benchmark Stanford Gset (z zapisem checkpointow).</p>"
        "<div class='grid'>"
        f"<div class='m'><span>Zwyciezca Adaptive</span><strong>{html.escape(ad['selected_candidate']['algorithm'])}</strong></div>"
        f"<div class='m'><span>Adaptive Test Mean</span><strong>{ad['test_mean_score']:.3f}</strong></div>"
        f"<div class='m'><span>Lider Head-to-Head</span><strong>{html.escape(h2h_rows[0]['algorithm'])}</strong></div>"
        f"<div class='m'><span>Instancje Gset</span><strong>{len(gset_rows)}</strong></div>"
        "</div></div>"
        f"<div class='card'><h2>1. Pojedynek Head-to-Head (10 algorytmow)</h2>{h2h_svg}"
        "<table><thead><tr><th>Pozycja</th><th>Algorytm</th><th>Srednia (±SD)</th><th>Wygrane</th><th>Wilcoxon p</th><th>Czas</th></tr></thead>"
        f"<tbody>{h2h_trs}</tbody></table></div>"
        "<div class='card'><h2>2. Benchmark Referencyjny Stanford Gset</h2>"
        "<table><thead><tr><th>Instancja</th><th>n</th><th>m</th><th>Zwyciezca</th><th>Wynik HV5</th><th>Best-Known</th><th>Ratio</th><th>Czas</th></tr></thead>"
        f"<tbody>{gset_trs}</tbody></table></div></body></html>"
    )
    (out / "master_report.html").write_text(doc, encoding="utf-8")
