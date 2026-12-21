import csv
import html
import json
import math
from pathlib import Path
import time
from .research import graph_set, evaluate

def _stats(values: list[float]) -> tuple[float, float]:
    if not values:
        return 0.0, 0.0
    mean = sum(values) / len(values)
    var = sum((x - mean) ** 2 for x in values) / len(values)
    return mean, math.sqrt(var)

def wilcoxon_signed_rank_test(x: list[float], y: list[float]) -> tuple[float, float]:
    """Dwustronny test rangowanych znaków Wilcoxona (przybliżenie normalne z korektą ciągłości)."""
    diffs = [a - b for a, b in zip(x, y) if abs(a - b) > 1e-12]
    n = len(diffs)
    if n == 0:
        return 0.0, 1.0
    ranked = sorted(enumerate(diffs), key=lambda item: abs(item[1]))
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and abs(abs(ranked[j + 1][1]) - abs(ranked[i][1])) <= 1e-12:
            j += 1
        avg_rank = (i + j + 2) / 2.0
        for k in range(i, j + 1):
            ranks[ranked[k][0]] = avg_rank
        i = j + 1

    w_plus = sum(r for r, d in zip(ranks, diffs) if d > 0)
    w_minus = sum(r for r, d in zip(ranks, diffs) if d < 0)
    w_stat = min(w_plus, w_minus)

    mean_w = n * (n + 1) / 4.0
    sd_w = math.sqrt(n * (n + 1) * (2 * n + 1) / 24.0)
    if sd_w == 0:
        return w_stat, 1.0
    z = (abs(w_stat - mean_w) - 0.5) / sd_w
    p_val = math.erfc(max(0.0, z) / math.sqrt(2.0))
    return round(w_stat, 2), round(min(1.0, p_val), 5)

def run_head_to_head(cfg: dict, output_dir: str) -> list[dict]:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    test_graphs = graph_set(cfg, "test")
    candidates = cfg["initial_candidates"]
    results = []
    per_graph_scores: dict[str, list[int]] = {}
    per_graph_rows = []

    for cand in candidates:
        label = f"{cand['algorithm']} ({json.dumps(cand.get('params', {}), sort_keys=True)})"
        short_name = cand["algorithm"]
        t0 = time.perf_counter()
        mean_score, mean_ratio, rows = evaluate(test_graphs, cand, cfg, "test")
        for row in rows:
            per_graph_rows.append({
                "graph_index": row["graph_index"],
                "algorithm": short_name,
                "params": json.dumps(cand.get("params", {}), sort_keys=True),
                "score": row["score"],
                "optimum": row["optimum"],
                "approximation_ratio": row["approximation_ratio"],
            })

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        scores = [r["score"] for r in rows]
        per_graph_scores[label] = scores
        _, std_score = _stats([float(s) for s in scores])

        ratios = [r["approximation_ratio"] for r in rows if r["approximation_ratio"] is not None]
        _, std_ratio = _stats(ratios) if ratios else (0.0, 0.0)
        opt_hits = sum(1 for r in rows if r["optimum"] is not None and r["score"] == r["optimum"])

        results.append({
            "rank": 0,
            "algorithm": short_name,
            "params": json.dumps(cand.get("params", {}), sort_keys=True),
            "label": label,
            "mean_score": round(mean_score, 3),
            "std_score": round(std_score, 3),
            "min_score": min(scores) if scores else 0,
            "max_score": max(scores) if scores else 0,
            "mean_ratio": round(mean_ratio, 4) if mean_ratio is not None else None,
            "std_ratio": round(std_ratio, 4) if ratios else None,
            "exact_optimum_hits": opt_hits if ratios else None,
            "total_graphs": len(test_graphs),
            "wins": 0,
            "p_vs_leader": None,
            "time_ms": elapsed_ms,
        })

    per_graph_path = out / "head_to_head_per_graph.csv"
    per_graph_fields = [
        "graph_index", "algorithm", "params",
        "score", "optimum", "approximation_ratio",
    ]
    with per_graph_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=per_graph_fields)
        writer.writeheader()
        writer.writerows(per_graph_rows)

    n_graphs = len(test_graphs)
    for g_idx in range(n_graphs):
        best_on_graph = max(per_graph_scores[r["label"]][g_idx] for r in results)
        for r in results:
            if per_graph_scores[r["label"]][g_idx] == best_on_graph:
                r["wins"] += 1

    results.sort(key=lambda r: (-r["mean_score"], -r["wins"], r["time_ms"]))
    leader_scores = [float(x) for x in per_graph_scores[results[0]["label"]]]

    for i, r in enumerate(results, start=1):
        r["rank"] = i
        if i == 1:
            r["p_vs_leader"] = 1.0
        else:
            cand_scores = [float(x) for x in per_graph_scores[r["label"]]]
            _, p_val = wilcoxon_signed_rank_test(leader_scores, cand_scores)
            r["p_vs_leader"] = p_val

    csv_path = out / "head_to_head.csv"
    if results:
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
            writer.writeheader()
            writer.writerows(results)

    (out / "head_to_head.json").write_text(json.dumps(results, indent=2) + chr(10), encoding="utf-8")
    svg_chart = _render_h2h_svg(results, cfg)
    (out / "head_to_head.svg").write_text(svg_chart, encoding="utf-8")
    _write_h2h_html(out, cfg, results, per_graph_scores, svg_chart)
    return results

def _render_h2h_svg(results: list[dict], cfg: dict, w: int = 820, h: int = 340) -> str:
    if not results:
        return "<svg xmlns='http://www.w3.org/2000/svg' width='400' height='50'><text x='10' y='30'>Brak wynikow</text></svg>"

    pl, pr, pt, pb = 65, 30, 42, 68
    pw, ph = w - pl - pr, h - pt - pb
    max_val = max(r["mean_score"] + r["std_score"] for r in results) * 1.12 or 1.0
    n = len(results)
    gap = pw / n
    bw = max(20.0, gap * 0.56)

    palette = ["#0d9488", "#2563eb", "#7c3aed", "#d97706", "#db2777", "#475569", "#94a3b8"]
    bars, labels, grid = [], [], []

    for i, r in enumerate(results):
        val, std = r["mean_score"], r["std_score"]
        bh = (val / max_val) * ph
        bx = pl + i * gap + (gap - bw) / 2
        by = pt + ph - bh
        col = palette[i % len(palette)]
        tip = html.escape(f"#{r['rank']} {r['label']}: mean={val:.2f} (±{std:.2f}), wins={r['wins']}/{r['total_graphs']}, p={r['p_vs_leader']}, time={r['time_ms']}ms")

        bars.append(f"<rect x='{bx:.1f}' y='{by:.1f}' width='{bw:.1f}' height='{max(2.0, bh):.1f}' fill='{col}' rx='4'><title>{tip}</title></rect>")
        y_top = pt + ph - (min(max_val, val + std) / max_val) * ph
        y_bot = pt + ph - (max(0.0, val - std) / max_val) * ph
        cx = bx + bw / 2
        bars.append(f"<line x1='{cx:.1f}' y1='{y_top:.1f}' x2='{cx:.1f}' y2='{y_bot:.1f}' stroke='#0f172a' stroke-width='1.5'/>")
        bars.append(f"<line x1='{cx-4:.1f}' y1='{y_top:.1f}' x2='{cx+4:.1f}' y2='{y_top:.1f}' stroke='#0f172a' stroke-width='1.5'/>")
        bars.append(f"<line x1='{cx-4:.1f}' y1='{y_bot:.1f}' x2='{cx+4:.1f}' y2='{y_bot:.1f}' stroke='#0f172a' stroke-width='1.5'/>")
        bars.append(f"<text x='{cx:.1f}' y='{y_top - 6:.1f}' font-size='10.5' font-weight='600' text-anchor='middle' fill='#0f172a'>{val:.2f}</text>")

        short = r["algorithm"].replace("_algorithm", "").replace("_search", "")
        labels.append(f"<text x='{cx:.1f}' y='{pt + ph + 18:.1f}' font-size='10.5' font-weight='600' text-anchor='middle' fill='#1e293b'>#{r['rank']} {html.escape(short)}</text>")
        labels.append(f"<text x='{cx:.1f}' y='{pt + ph + 33:.1f}' font-size='9.5' text-anchor='middle' fill='#64748b'>w:{r['wins']}/{r['total_graphs']}</text>")

    for s in range(5):
        v = (s / 4) * max_val
        gy = pt + ph - (s / 4) * ph
        grid.append(f"<line x1='{pl}' y1='{gy:.1f}' x2='{w - pr}' y2='{gy:.1f}' stroke='#e2e8f0' stroke-dasharray='3,3'/>")
        grid.append(f"<text x='{pl - 8}' y='{gy + 4:.1f}' font-size='11' text-anchor='end' fill='#64748b'>{v:.0f}</text>")

    prob = cfg.get("problem", "max_cut").upper()
    gtype = cfg.get("graph_type", "erdos_renyi")
    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w} {h}' width='100%' style='max-width:{w}px;font-family:sans-serif;background:#fff;border:1px solid #e2e8f0;border-radius:8px;'>"
        f"<text x='{pl}' y='24' font-size='14' font-weight='600' fill='#0f172a'>Head-to-Head [{prob} | {gtype}]: Sredni wynik (±1 SD)</text>"
        f"{''.join(grid)}<line x1='{pl}' y1='{pt+ph}' x2='{w-pr}' y2='{pt+ph}' stroke='#94a3b8'/>"
        f"{''.join(bars)}{''.join(labels)}</svg>"
    )

def _write_h2h_html(out: Path, cfg: dict, results: list[dict], per_graph: dict[str, list[int]], svg_chart: str) -> None:
    rows_html = []
    for r in results:
        rat = f"{r['mean_ratio']:.4f} (±{r['std_ratio']:.3f})" if r["mean_ratio"] is not None else "N/A"
        opt_h = f"{r['exact_optimum_hits']}/{r['total_graphs']}" if r["exact_optimum_hits"] is not None else "N/A"
        if r["rank"] == 1:
            pval_str = "<b>Lider</b>"
        else:
            sig = " *" if (r["p_vs_leader"] is not None and r["p_vs_leader"] < 0.05) else ""
            pval_str = f"{r['p_vs_leader']:.5f}{sig}"
        badge = " style='background:#f0fdf4;'" if r["rank"] == 1 else ""
        rows_html.append(
            f"<tr{badge}><td><b>#{r['rank']}</b></td><td><code>{html.escape(r['algorithm'])}</code></td>"
            f"<td><code>{html.escape(r['params'])}</code></td>"
            f"<td><b>{r['mean_score']:.3f}</b> ± {r['std_score']:.2f}</td>"
            f"<td>{rat}</td><td>{opt_h}</td>"
            f"<td><b>{r['wins']}/{r['total_graphs']}</b></td><td>{pval_str}</td><td>{r['time_ms']:.1f} ms</td></tr>"
        )

    n_show = min(15, cfg["test_graphs"])
    hdr_graphs = "".join(f"<th>G{i}</th>" for i in range(n_show))
    matrix_rows = []
    for r in results:
        sc_list = per_graph[r["label"]][:n_show]
        cells = []
        for g_idx, sc in enumerate(sc_list):
            best_g = max(per_graph[other["label"]][g_idx] for other in results)
            style = " style='background:#dcfce7;font-weight:700;color:#166534;'" if sc == best_g else ""
            cells.append(f"<td{style}>{sc}</td>")
        matrix_rows.append(f"<tr><td><code>{html.escape(r['algorithm'])}</code></td>{''.join(cells)}</tr>")

    prob = cfg.get("problem", "max_cut").upper()
    gtype = cfg.get("graph_type", "erdos_renyi")
    doc = (
        "<!DOCTYPE html><html lang='pl'><head><meta charset='utf-8'><title>HV5 Head-to-Head Report v0.8.0</title>"
        "<style>body{font-family:sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;background:#f8fafc;color:#1e293b}"
        ".card{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:1.25rem 1.5rem;margin-bottom:1.5rem}"
        "h1,h2{color:#0f172a;margin-top:0}table{width:100%;border-collapse:collapse;font-size:.87rem}"
        "th,td{text-align:left;padding:.55rem;border-bottom:1px solid #e2e8f0}th{background:#f1f5f9}"
        "code{background:#f1f5f9;padding:.15rem .35rem;border-radius:4px;font-size:.82rem}</style></head><body>"
        "<div class='card'><h1>HV5 Research Engine — Head-to-Head (v0.8.0)</h1>"
        f"<p>Problem: <b>{prob}</b> | Typ grafu: <b>{gtype}</b> | Pula testowa: <b>{cfg['test_graphs']} grafow</b> (<code>n={cfg['vertices']}</code>, <code>p={cfg['edge_probability']}</code>).</p>"
        f"{svg_chart}</div>"
        "<div class='card'><h2>1. Ranking zbiorczy (z testem istotnosci Wilcoxona vs Lider; * oznacza p &lt; 0.05)</h2>"
        "<table><thead><tr><th>Miejsce</th><th>Algorytm</th><th>Parametry</th><th>Wynik (Mean ± SD)</th><th>Ratio (vs Opt)</th><th>Trafienia Opt</th><th>Wygrane</th><th>Wilcoxon p</th><th>Czas</th></tr></thead>"
        f"<tbody>{''.join(rows_html)}</tbody></table></div>"
        f"<div class='card'><h2>2. Macierz wynikow na pojedynczych grafach (pierwsze {n_show} instancji, zielony = najlepszy wynik)</h2>"
        f"<div style='overflow-x:auto'><table><thead><tr><th>Algorytm</th>{hdr_graphs}</tr></thead><tbody>{''.join(matrix_rows)}</tbody></table></div></div>"
        "</body></html>"
    )
    (out / "head_to_head_report.html").write_text(doc, encoding="utf-8")
