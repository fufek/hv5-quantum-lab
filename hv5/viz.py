from pathlib import Path
import html

def _esc(t: str) -> str:
    return html.escape(str(t))

def render_convergence_svg(evals: list[dict], w: int = 720, h: int = 300) -> str:
    if not evals:
        return "<svg xmlns='http://www.w3.org/2000/svg' width='400' height='50'><text x='10' y='30'>Brak danych</text></svg>"
    pl, pr, pt, pb = 60, 25, 38, 48
    pw, ph = w - pl - pr, h - pt - pb
    scores = [r["mean_train_score"] for r in evals]
    lo, hi = min(scores) * 0.95, max(scores) * 1.02
    if hi <= lo:
        hi = lo + 1.0
    n = len(scores)
    pts, dots, lbls, grid = [], [], [], []
    for i, r in enumerate(evals):
        x = pl + (i / max(1, n - 1)) * pw if n > 1 else pl + pw / 2
        y = pt + ph - ((r["mean_train_score"] - lo) / (hi - lo)) * ph
        pts.append(f"{x:.1f},{y:.1f}")
        tip = _esc(f"#{i+1} (R{r['round']}): {r['candidate']['algorithm']} {r['candidate'].get('params', {})} = {r['mean_train_score']:.2f}")
        dots.append(f"<circle cx='{x:.1f}' cy='{y:.1f}' r='5' fill='#2563eb' stroke='#fff' stroke-width='1.5'><title>{tip}</title></circle>")
        lbls.append(f"<text x='{x:.1f}' y='{h - 18}' font-size='11' text-anchor='middle' fill='#475569'>#{i+1}</text>")
    for s in range(5):
        val = lo + (s / 4) * (hi - lo)
        gy = pt + ph - (s / 4) * ph
        grid.append(f"<line x1='{pl}' y1='{gy:.1f}' x2='{w - pr}' y2='{gy:.1f}' stroke='#e2e8f0' stroke-dasharray='3,3'/>")
        grid.append(f"<text x='{pl - 8}' y='{gy + 4:.1f}' font-size='11' text-anchor='end' fill='#64748b'>{val:.1f}</text>")
    line = f"<polyline fill='none' stroke='#2563eb' stroke-width='2.5' points='{' '.join(pts)}'/>" if n > 1 else ""
    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w} {h}' width='100%' style='max-width:{w}px;font-family:sans-serif;background:#fff;border:1px solid #e2e8f0;border-radius:8px;'>"
        f"<text x='{pl}' y='24' font-size='14' font-weight='600' fill='#0f172a'>Krzywa ewaluacji kandydatow (Mean Train Score)</text>"
        f"{''.join(grid)}<line x1='{pl}' y1='{pt}' x2='{pl}' y2='{pt+ph}' stroke='#94a3b8'/>"
        f"<line x1='{pl}' y1='{pt+ph}' x2='{w-pr}' y2='{pt+ph}' stroke='#94a3b8'/>"
        f"{line}{''.join(dots)}{''.join(lbls)}</svg>"
    )

def render_challenge_svg(rows: list[dict], w: int = 720, h: int = 280) -> str:
    comp = [r for r in rows if r.get("approximation_ratio") is not None]
    if not comp:
        return "<svg xmlns='http://www.w3.org/2000/svg' width='450' height='50'><text x='10' y='30'>Brak dokladnego optimum</text></svg>"
    pl, pr, pt, pb = 55, 25, 38, 40
    pw, ph = w - pl - pr, h - pt - pb
    srows = sorted(comp, key=lambda r: (r["approximation_ratio"], r["graph_index"]))
    n = len(srows)
    bw, gap = max(2.0, (pw / n) * 0.78), pw / n
    lo = max(0.0, min(r["approximation_ratio"] for r in srows) - 0.05)
    hi = 1.02
    bars, grid = [], []
    for i, r in enumerate(srows):
        rat = r["approximation_ratio"]
        bh = ((rat - lo) / (hi - lo)) * ph
        bx = pl + i * gap + (gap - bw) / 2
        by = pt + ph - bh
        col = "#dc2626" if i < 5 else "#0d9488"
        tip = _esc(f"Graf #{r['graph_index']}: ratio={rat:.4f} ({r['score']}/{r['optimum']}), gestosc={r.get('density', '?')}")
        bars.append(f"<rect x='{bx:.1f}' y='{by:.1f}' width='{bw:.1f}' height='{max(1.0, bh):.1f}' fill='{col}' rx='1.5'><title>{tip}</title></rect>")
    for s in range(5):
        val = lo + (s / 4) * (hi - lo)
        gy = pt + ph - (s / 4) * ph
        grid.append(f"<line x1='{pl}' y1='{gy:.1f}' x2='{w - pr}' y2='{gy:.1f}' stroke='#e2e8f0' stroke-dasharray='3,3'/>")
        grid.append(f"<text x='{pl - 8}' y='{gy + 4:.1f}' font-size='11' text-anchor='end' fill='#64748b'>{val:.2f}</text>")
    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w} {h}' width='100%' style='max-width:{w}px;font-family:sans-serif;background:#fff;border:1px solid #e2e8f0;border-radius:8px;'>"
        f"<text x='{pl}' y='24' font-size='14' font-weight='600' fill='#0f172a'>Rozklad Approximation Ratio na zbiorze Challenge (czerwone = top 5 najtrudniejszych)</text>"
        f"{''.join(grid)}<line x1='{pl}' y1='{pt+ph}' x2='{w-pr}' y2='{pt+ph}' stroke='#94a3b8'/>"
        f"{''.join(bars)}</svg>"
    )

def write_visual_artifacts(out_dir: Path, summary: dict, evals: list[dict], crows: list[dict], worst: list[dict]) -> None:
    c_svg = render_convergence_svg(evals)
    ch_svg = render_challenge_svg(crows)
    (out_dir / "convergence.svg").write_text(c_svg, encoding="utf-8")
    (out_dir / "challenge_dist.svg").write_text(ch_svg, encoding="utf-8")
    w_html = "".join(
        f"<tr><td>#{r['graph_index']}</td><td>{r.get('density', '-')}</td><td>{r['score']}</td><td>{r['optimum']}</td><td><b>{r['approximation_ratio']:.4f}</b></td></tr>"
        for r in worst
    ) or "<tr><td colspan='5'>Brak danych</td></tr>"
    r_str = f"{summary['test_mean_approximation_ratio']:.4f}" if summary["test_mean_approximation_ratio"] is not None else "N/A"
    doc = (
        "<!DOCTYPE html><html lang='pl'><head><meta charset='utf-8'><title>HV5 Report</title>"
        "<style>body{font-family:sans-serif;max-width:860px;margin:2rem auto;padding:0 1rem;background:#f8fafc;color:#1e293b}"
        ".card{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:1.25rem;margin-bottom:1.5rem}"
        ".grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:1rem}"
        ".m{background:#f1f5f9;padding:.8rem;border-radius:8px}.m span{display:block;font-size:.8rem;color:#64748b}.m strong{font-size:1.2rem}"
        "table{width:100%;border-collapse:collapse;margin-top:.75rem}th,td{text-align:left;padding:.55rem;border-bottom:1px solid #e2e8f0}</style></head><body>"
        f"<div class='card'><h1>HV5 Research Engine — v{summary['version']}</h1>"
        f"<p>Wybrany kandydat: <code>{_esc(summary['selected_candidate'])}</code></p>"
        "<div class='grid'>"
        f"<div class='m'><span>Train Mean</span><strong>{summary['training_mean_score']:.3f}</strong></div>"
        f"<div class='m'><span>Test Mean</span><strong>{summary['test_mean_score']:.3f}</strong></div>"
        f"<div class='m'><span>Test Ratio</span><strong>{r_str}</strong></div>"
        f"<div class='m'><span>Kandydaci</span><strong>{summary['adaptive_candidates_evaluated']}</strong></div>"
        "</div></div>"
        f"<div class='card'><h2>1. Postep adaptacji</h2>{c_svg}</div>"
        f"<div class='card'><h2>2. Odpornosc na puli Challenge</h2>{ch_svg}"
        "<h3>Top 5 najtrudniejszych instancji</h3><table><thead><tr><th>Graf</th><th>Gestosc</th><th>Wynik</th><th>Optimum</th><th>Ratio</th></tr></thead>"
        f"<tbody>{w_html}</tbody></table></div></body></html>"
    )
    (out_dir / "report.html").write_text(doc, encoding="utf-8")
