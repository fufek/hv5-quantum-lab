import html
import json
import math
from pathlib import Path
import random
import time
from .algorithms import _delta_change, _max_colors, _candidate_moves, _random_domain_val, greedy
from .gset import fetch_gset_instance, GSET_BEST_KNOWN
from .graph import load_gset_graph

def trace_anytime_run(
    graph,
    algorithm: str = "tabu_search",
    params: dict | None = None,
    problem: str = "max_cut",
    seed: int = 42,
    sample_every_ms: float = 25.0,
) -> dict:
    """Rejestruje przebieg optymalizacji w czasie rzeczywistym (Anytime Convergence Curve)."""
    params = dict(params or {})
    rng = random.Random(seed)
    k_max = _max_colors(graph)
    t0 = time.perf_counter()

    if problem == "mis":
        cur = [0] * graph.n
    elif problem == "coloring":
        cur = greedy(graph, randomized=True, problem="coloring", seed=seed)
    else:
        cur = [rng.randrange(2) for _ in range(graph.n)]

    val = graph.evaluate_objective(cur, problem)
    best = cur.copy()
    best_val = val

    trajectory = [{"time_ms": 0.0, "step": 0, "current_score": val, "best_score": best_val}]
    last_sample_ms = 0.0

    if algorithm == "tabu_search":
        steps = int(params.get("steps", 10000))
        tenure = int(params.get("tenure", max(10, graph.n // 35)))
        tabu_until = {}
        # Szybka lista sąsiedztwa i przyrostowy wektor delt dla Max-Cut na dużych grafach
        use_fast_mc = (problem == "max_cut")
        adj = graph.adjacency
        deltas = [sum(w if cur[u] == cur[v] else -w for u, w in adj[v]) for v in range(graph.n)] if use_fast_mc else None

        for step in range(1, steps + 1):
            best_v, best_nv = -1, -1
            best_d = -10**18

            if use_fast_mc:
                for v in range(graph.n):
                    d = deltas[v]
                    nv = cur[v] ^ 1
                    is_tabu = step < tabu_until.get((v, nv), 0)
                    if (not is_tabu or (val + d > best_val)) and d > best_d:
                        best_d = d
                        best_v, best_nv = v, nv
            else:
                order = list(range(graph.n))
                rng.shuffle(order)
                for v in order:
                    for nv in _candidate_moves(cur, v, problem, k_max):
                        d = _delta_change(graph, cur, v, nv, problem)
                        is_tabu = step < tabu_until.get((v, nv), 0)
                        if (not is_tabu or (val + d > best_val)) and d > best_d:
                            best_d = d
                            best_v, best_nv = v, nv

            if best_v == -1:
                break

            old_c = cur[best_v]
            cur[best_v] = best_nv
            val += best_d
            tabu_until[(best_v, old_c)] = step + tenure

            if use_fast_mc:
                deltas[best_v] = -deltas[best_v]
                for u, w in adj[best_v]:
                    deltas[u] += (2 * w if cur[u] == cur[best_v] else -2 * w)

            improved = False
            if val > best_val:
                best_val = val
                best = cur.copy()
                improved = True

            now_ms = (time.perf_counter() - t0) * 1000.0
            if improved or (now_ms - last_sample_ms >= sample_every_ms) or step == steps:
                trajectory.append({
                    "time_ms": round(now_ms, 2),
                    "step": step,
                    "current_score": val,
                    "best_score": best_val,
                })
                last_sample_ms = now_ms

    elif algorithm == "simulated_annealing":
        steps = int(params.get("steps", 50000))
        t_start = float(params.get("t_start", 10.0))
        t_end = float(params.get("t_end", 0.01))
        decay = (t_end / t_start) ** (1.0 / max(1, steps))
        temp = t_start
        for step in range(1, steps + 1):
            v = rng.randrange(graph.n)
            moves = _candidate_moves(cur, v, problem, k_max)
            if not moves:
                continue
            nv = rng.choice(moves)
            d = _delta_change(graph, cur, v, nv, problem)
            improved = False
            if d > 0 or rng.random() < math.exp(max(-50.0, d / temp)):
                cur[v] = nv
                val += d
                if val > best_val:
                    best_val = val
                    best = cur.copy()
                    improved = True
            temp *= decay
            now_ms = (time.perf_counter() - t0) * 1000.0
            if improved or (now_ms - last_sample_ms >= sample_every_ms) or step == steps:
                trajectory.append({
                    "time_ms": round(now_ms, 2),
                    "step": step,
                    "current_score": val,
                    "best_score": best_val,
                })
                last_sample_ms = now_ms
    else:
        raise ValueError(f"Anytime tracing obsluguje 'tabu_search' oraz 'simulated_annealing' (otrzymano: {algorithm})")

    total_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "algorithm": algorithm,
        "params": params,
        "problem": problem,
        "vertices": graph.n,
        "edges": len(graph.edges),
        "best_score": best_val,
        "total_time_ms": total_ms,
        "points_recorded": len(trajectory),
        "trajectory": trajectory,
        "assignment": best,
    }

def render_anytime_html(
    instance_name: str,
    traces: list[dict],
    output_dir: str,
    bkv: int | None = None,
) -> None:
    """Niespodzianka: Generuje interaktywny pulpit Anytime Convergence (porównanie wielu profili w czasie rzeczywistym + linia BKV)."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    w, h = 820, 380
    pl, pr, pt, pb = 70, 30, 45, 55
    pw, ph = w - pl - pr, h - pt - pb

    max_time = max((t["total_time_ms"] for t in traces), default=1.0)
    if max_time <= 0:
        max_time = 1.0

    all_scores = [pt_item["best_score"] for t in traces for pt_item in t["trajectory"]]
    if bkv is not None:
        all_scores.append(bkv)
    lo = min(all_scores) * 0.96 if all_scores else 0.0
    hi = max(all_scores) * 1.015 if all_scores else 1.0
    if hi <= lo:
        hi = lo + 1.0

    colors = ["#2563eb", "#16a34a", "#d97706", "#7c3aed", "#dc2626"]
    polylines = []
    legend_items = []

    for idx, tr in enumerate(traces):
        col = colors[idx % len(colors)]
        pts = []
        for p in tr["trajectory"]:
            x = pl + (p["time_ms"] / max_time) * pw
            y = pt + ph - ((p["best_score"] - lo) / (hi - lo)) * ph
            pts.append(f"{x:.1f},{y:.1f}")
        label = f"{tr['algorithm']} {tr['params']} -> {tr['best_score']} ({tr['total_time_ms']}ms)"
        polylines.append(f"<polyline fill='none' stroke='{col}' stroke-width='2.6' points='{' '.join(pts)}'/>")
        legend_items.append(f"<div style='display:flex;align-items:center;gap:8px;font-size:0.88rem'><span style='width:14px;height:4px;background:{col};display:inline-block'></span><code>{html.escape(label)}</code></div>")

    grid = []
    for s in range(5):
        val = lo + (s / 4) * (hi - lo)
        gy = pt + ph - (s / 4) * ph
        grid.append(f"<line x1='{pl}' y1='{gy:.1f}' x2='{w - pr}' y2='{gy:.1f}' stroke='#e2e8f0' stroke-dasharray='3,3'/>")
        grid.append(f"<text x='{pl - 8}' y='{gy + 4:.1f}' font-size='11' text-anchor='end' fill='#64748b'>{val:.0f}</text>")

    for s in range(5):
        t_val = (s / 4) * max_time
        gx = pl + (s / 4) * pw
        grid.append(f"<text x='{gx:.1f}' y='{h - 22}' font-size='11' text-anchor='middle' fill='#64748b'>{t_val:.0f} ms</text>")

    bkv_line = ""
    if bkv is not None:
        by = pt + ph - ((bkv - lo) / (hi - lo)) * ph
        bkv_line = (
            f"<line x1='{pl}' y1='{by:.1f}' x2='{w - pr}' y2='{by:.1f}' stroke='#dc2626' stroke-width='1.8' stroke-dasharray='6,4'/>"
            f"<text x='{w - pr - 5}' y='{by - 6:.1f}' font-size='11' font-weight='700' text-anchor='end' fill='#dc2626'>Best-Known Literature ({bkv})</text>"
        )

    svg = (
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w} {h}' width='100%' style='max-width:{w}px;background:#fff;border:1px solid #e2e8f0;border-radius:10px;font-family:sans-serif'>"
        f"<text x='{pl}' y='26' font-size='14.5' font-weight='700' fill='#0f172a'>Anytime Convergence Curve — {html.escape(instance_name)} (n={traces[0]['vertices']}, m={traces[0]['edges']})</text>"
        f"{''.join(grid)}{bkv_line}"
        f"<line x1='{pl}' y1='{pt}' x2='{pl}' y2='{pt+ph}' stroke='#94a3b8'/>"
        f"<line x1='{pl}' y1='{pt+ph}' x2='{w-pr}' y2='{pt+ph}' stroke='#94a3b8'/>"
        f"{''.join(polylines)}"
        f"<text x='{w / 2:.1f}' y='{h - 4}' font-size='11' text-anchor='middle' fill='#64748b'>Czas wykonania (ms)</text>"
        f"</svg>"
    )

    best_overall = max(tr["best_score"] for tr in traces)
    ratio_txt = f"{best_overall / bkv:.4f} (gap {(bkv - best_overall) / bkv * 100:.2f}%)" if bkv else "N/A"

    doc = (
        "<!DOCTYPE html><html lang='pl'><head><meta charset='utf-8'><title>HV5 Anytime Convergence</title>"
        "<style>body{font-family:sans-serif;max-width:900px;margin:2rem auto;padding:0 1rem;background:#f8fafc;color:#1e293b}"
        ".card{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:1.25rem 1.5rem;margin-bottom:1.5rem}"
        "code{background:#f1f5f9;padding:.15rem .4rem;border-radius:4px}</style></head><body>"
        f"<div class='card'><h1>HV5 Anytime Convergence — {html.escape(instance_name)}</h1>"
        f"<p>Najlepszy wynik: <b>{best_overall}</b> | Best-Known: <b>{bkv or 'N/A'}</b> | Ratio: <b>{ratio_txt}</b></p>"
        f"<div style='display:flex;flex-direction:column;gap:6px;margin-top:10px'>{''.join(legend_items)}</div></div>"
        f"<div class='card'>{svg}</div></body></html>"
    )
    (out / "anytime_report.html").write_text(doc, encoding="utf-8")
    (out / "anytime_traces.json").write_text(json.dumps(traces, indent=2) + chr(10), encoding="utf-8")

def run_gset_anytime_study(instance_name: str, profiles: list[dict], output_dir: str, seed: int = 42, cache_dir: str = "data/gset") -> list[dict]:
    gpath = fetch_gset_instance(instance_name, cache_dir=cache_dir)
    graph = load_gset_graph(gpath)
    bkv = GSET_BEST_KNOWN.get(instance_name)
    traces = []
    for idx, prof in enumerate(profiles):
        tr = trace_anytime_run(
            graph,
            algorithm=prof["algorithm"],
            params=prof.get("params", {}),
            problem="max_cut",
            seed=seed + idx,
        )
        traces.append(tr)
        rat_s = f" | ratio={tr['best_score']/bkv:.4f} (gap={(bkv-tr['best_score'])/bkv*100:.2f}%)" if bkv else ""
        print(f"  [{instance_name}] {tr['algorithm']} {tr['params']} -> best={tr['best_score']}{rat_s} | time={tr['total_time_ms']}ms")
    render_anytime_html(instance_name, traces, output_dir, bkv=bkv)
    return traces
