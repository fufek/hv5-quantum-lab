import csv
from dataclasses import asdict
import html
import json
from pathlib import Path
import time
from .research import execute

def run_benchmark(bench_cfg: dict, output_dir: str) -> list[dict]:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    base_cfg = dict(bench_cfg["base_config"])
    grid = bench_cfg["scenarios"]
    rows = []

    for idx, sc in enumerate(grid):
        name = sc.get("name", f"scenario_{idx+1}")
        cfg = dict(base_cfg)
        cfg.update({k: v for k, v in sc.items() if k != "name"})
        # Przesunięcie seeda dla każdego scenariusza, aby pule grafów były niezależne
        cfg["seed"] = int(base_cfg["seed"]) + idx * 10_000_000

        sc_dir = out / name
        t0 = time.perf_counter()
        summary = execute(cfg, str(sc_dir))
        elapsed = round(time.perf_counter() - t0, 3)

        sel = summary["selected_candidate"]
        row = {
            "scenario": name,
            "vertices": cfg["vertices"],
            "edge_probability": cfg["edge_probability"],
            "winner_algorithm": sel["algorithm"],
            "winner_params": json.dumps(sel.get("params", {}), sort_keys=True),
            "train_mean_score": round(summary["training_mean_score"], 3),
            "test_mean_score": round(summary["test_mean_score"], 3),
            "test_mean_ratio": round(summary["test_mean_approximation_ratio"], 4) if summary["test_mean_approximation_ratio"] is not None else None,
            "worst_challenge_ratio": round(summary["worst_observed_ratio"], 4) if summary["worst_observed_ratio"] is not None else None,
            "candidates_evaluated": summary["adaptive_candidates_evaluated"],
            "elapsed_sec": elapsed,
        }
        rows.append(row)
        print(f"  [{idx+1}/{len(grid)}] {name}: n={cfg['vertices']}, p={cfg['edge_probability']} -> {row['winner_algorithm']} (test={row['test_mean_score']}, time={elapsed}s)")

    # Zapis CSV
    csv_path = out / "benchmark_summary.csv"
    if rows:
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

    # Zapis JSON
    (out / "benchmark_summary.json").write_text(json.dumps(rows, indent=2) + chr(10), encoding="utf-8")

    # Generowanie wykresu SVG porównującego Test Mean Score między scenariuszami
    svg_chart = _render_benchmark_svg(rows)
    (out / "benchmark_chart.svg").write_text(svg_chart, encoding="utf-8")

    # Zbiorczy raport HTML
    _write_benchmark_html(out, rows, svg_chart)
    return rows

def _render_benchmark_svg(rows: list[dict], w: int = 780, h: int = 320) -> str:
    if not rows:
        return "<svg xmlns='http://www.w3.org/2000/svg' width='400' height='50'><text x='10' y='30'>Brak wynikow</text></svg>"
    pl, pr, pt, pb = 65, 25, 42, 70
    pw, ph = w - pl - pr, h - pt - pb
    max_val = max(r["test_mean_score"] for r in rows) * 1.12 or 1.0
    n = len(rows)
    gap = pw / n
    bw = max(14.0, gap * 0.62)

    palette = {
        "local_search": "#2563eb",
        "tabu_search": "#0d9488",
        "genetic_algorithm": "#7c3aed",
        "simulated_annealing": "#d97706",
        "random_search": "#64748b",
        "greedy": "#475569",
    }

    bars, labels, grid = [], [], []
    for i, r in enumerate(rows):
        val = r["test_mean_score"]
        bh = (val / max_val) * ph
        bx = pl + i * gap + (gap - bw) / 2
        by = pt + ph - bh
        col = palette.get(r["winner_algorithm"], "#2563eb")
        tip = html.escape(f"{r['scenario']} (n={r['vertices']}, p={r['edge_probability']}): {r['winner_algorithm']} {r['winner_params']} -> {val:.2f}")
        bars.append(f"<rect x='{bx:.1f}' y='{by:.1f}' width='{bw:.1f}' height='{max(2.0, bh):.1f}' fill='{col}' rx='3'><title>{tip}</title></rect>")
        bars.append(f"<text x='{bx + bw/2:.1f}' y='{by - 5:.1f}' font-size='10' font-weight='600' text-anchor='middle' fill='#1e293b'>{val:.1f}</text>")
        labels.append(f"<text x='{bx + bw/2:.1f}' y='{pt + ph + 16}' font-size='10' text-anchor='middle' fill='#334155'>n={r['vertices']}</text>")
        labels.append(f"<text x='{bx + bw/2:.1f}' y='{pt + ph + 29}' font-size='10' text-anchor='middle' fill='#64748b'>p={r['edge_probability']}</text>")

    for s in range(5):
        v = (s / 4) * max_val
        gy = pt + ph - (s / 4) * ph
        grid.append(f"<line x1='{pl}' y1='{gy:.1f}' x2='{w - pr}' y2='{gy:.1f}' stroke='#e2e8f0' stroke-dasharray='3,3'/>")
        grid.append(f"<text x='{pl - 8}' y='{gy + 4:.1f}' font-size='11' text-anchor='end' fill='#64748b'>{v:.0f}</text>")

    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w} {h}' width='100%' style='max-width:{w}px;font-family:sans-serif;background:#fff;border:1px solid #e2e8f0;border-radius:8px;'>"
        f"<text x='{pl}' y='24' font-size='14' font-weight='600' fill='#0f172a'>Porownanie Test Mean Score wg rozmiaru (n) i gestosci (p)</text>"
        f"{''.join(grid)}<line x1='{pl}' y1='{pt+ph}' x2='{w-pr}' y2='{pt+ph}' stroke='#94a3b8'/>"
        f"{''.join(bars)}{''.join(labels)}</svg>"
    )

def _write_benchmark_html(out: Path, rows: list[dict], svg_chart: str) -> None:
    tr_list = []
    for r in rows:
        rat = f"{r['test_mean_ratio']:.4f}" if r["test_mean_ratio"] is not None else "N/A (n > exact)"
        w_rat = f"{r['worst_challenge_ratio']:.4f}" if r["worst_challenge_ratio"] is not None else "N/A"
        link = f"<a href='{html.escape(r['scenario'])}/report.html'>Raport</a>"
        tr_list.append(
            f"<tr><td><b>{html.escape(r['scenario'])}</b></td><td>{r['vertices']}</td><td>{r['edge_probability']}</td>"
            f"<td><code>{html.escape(r['winner_algorithm'])}</code></td><td><code>{html.escape(r['winner_params'])}</code></td>"
            f"<td><b>{r['test_mean_score']:.3f}</b></td><td>{rat}</td><td>{w_rat}</td><td>{r['elapsed_sec']}s</td><td>{link}</td></tr>"
        )

    doc = (
        "<!DOCTYPE html><html lang='pl'><head><meta charset='utf-8'><title>HV5 Benchmark Report v0.6.0</title>"
        "<style>body{font-family:sans-serif;max-width:1040px;margin:2rem auto;padding:0 1rem;background:#f8fafc;color:#1e293b}"
        ".card{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:1.25rem 1.5rem;margin-bottom:1.5rem}"
        "h1,h2{color:#0f172a;margin-top:0}table{width:100%;border-collapse:collapse;font-size:.9rem}"
        "th,td{text-align:left;padding:.6rem;border-bottom:1px solid #e2e8f0}th{background:#f1f5f9}"
        "code{background:#f1f5f9;padding:.15rem .35rem;border-radius:4px;font-size:.82rem}"
        "a{color:#2563eb;text-decoration:none;font-weight:600}a:hover{text-decoration:underline}</style></head><body>"
        "<div class='card'><h1>HV5 Research Engine — Zbiorczy Benchmark (v0.6.0)</h1>"
        "<p>Porownanie zwycieskich heurystyk w zaleznosci od liczby wierzcholkow (<code>n</code>) oraz gestosci grafu (<code>p</code>).</p>"
        f"{svg_chart}</div>"
        "<div class='card'><h2>Tabela wynikow scenariuszy</h2>"
        "<table><thead><tr><th>Scenariusz</th><th>n</th><th>p</th><th>Zwyciezca</th><th>Parametry</th><th>Test Score</th><th>Test Ratio</th><th>Worst Challenge</th><th>Czas</th><th>Szczegoly</th></tr></thead>"
        f"<tbody>{''.join(tr_list)}</tbody></table></div></body></html>"
    )
    (out / "benchmark_report.html").write_text(doc, encoding="utf-8")
