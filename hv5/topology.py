import csv
import html
import json
from pathlib import Path
from .head2head import run_head_to_head

TOPOLOGIES = [
    ("erdos_renyi", "Erdos-Renyi (Losowy)"),
    ("barabasi_albert", "Barabasi-Albert (Bezskalowy)"),
    ("bipartite", "Bipartite (Dwudzielny)"),
]

def run_topology_matrix(base_cfg: dict, output_dir: str) -> list[dict]:
    """Porównuje wszystkie algorytmy na 3 różnych topologiach sieci jednocześnie i generuje macierz HTML/SVG."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    all_rows = []
    per_topo_results = {}

    for gtype, title in TOPOLOGIES:
        sub_cfg = dict(base_cfg)
        sub_cfg["graph_type"] = gtype
        sub_dir = out / f"topo_{gtype}"
        res = run_head_to_head(sub_cfg, str(sub_dir))
        per_topo_results[gtype] = (title, res)
        for r in res:
            all_rows.append({
                "topology": gtype,
                "topology_title": title,
                "rank": r["rank"],
                "algorithm": r["algorithm"],
                "mean_score": r["mean_score"],
                "std_score": r["std_score"],
                "wins": r["wins"],
                "total_graphs": r["total_graphs"],
                "p_vs_leader": r["p_vs_leader"],
                "time_ms": r["time_ms"],
            })

    csv_path = out / "topology_matrix.csv"
    if all_rows:
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
            writer.writeheader()
            writer.writerows(all_rows)

    (out / "topology_matrix.json").write_text(json.dumps(all_rows, indent=2) + chr(10), encoding="utf-8")
    _write_topology_html(out, base_cfg, per_topo_results)
    return all_rows

def _write_topology_html(out: Path, base_cfg: dict, per_topo: dict) -> None:
    algs = [c["algorithm"] for c in base_cfg["initial_candidates"]]
    headers = "".join(f"<th>{html.escape(title)}</th>" for _, title in TOPOLOGIES)

    matrix_rows = []
    for alg in algs:
        cells = []
        for gtype, _ in TOPOLOGIES:
            _, res_list = per_topo[gtype]
            match = next((r for r in res_list if r["algorithm"] == alg), None)
            if match:
                bg = " style='background:#dcfce7;font-weight:700;color:#166534;'" if match["rank"] == 1 else ""
                cells.append(f"<td{bg}><b>#{match['rank']}</b> &mdash; {match['mean_score']:.2f} <span style='color:#64748b;font-size:0.8em'>(w:{match['wins']}/{match['total_graphs']})</span></td>")
            else:
                cells.append("<td>-</td>")
        matrix_rows.append(f"<tr><td><code>{html.escape(alg)}</code></td>{''.join(cells)}</tr>")

    cards = []
    for gtype, (title, res_list) in per_topo.items():
        leader = res_list[0]
        cards.append(
            f"<div class='m'><span>{html.escape(title)}</span>"
            f"<strong>{html.escape(leader['algorithm'])}</strong>"
            f"<div style='font-size:0.82rem;color:#475569;margin-top:4px'>Mean: {leader['mean_score']:.2f} | <a href='topo_{gtype}/head_to_head_report.html'>Szczegoly &rarr;</a></div></div>"
        )

    prob = base_cfg.get("problem", "max_cut").upper()
    doc = (
        "<!DOCTYPE html><html lang='pl'><head><meta charset='utf-8'><title>HV5 Topology Matrix v1.0.0</title>"
        "<style>body{font-family:sans-serif;max-width:1050px;margin:2rem auto;padding:0 1rem;background:#f8fafc;color:#1e293b}"
        ".card{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:1.25rem 1.5rem;margin-bottom:1.5rem}"
        ".grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:1rem;margin-top:1rem}"
        ".m{background:#f1f5f9;padding:.9rem;border-radius:8px}.m span{display:block;font-size:.8rem;color:#64748b}.m strong{font-size:1.15rem}"
        "table{width:100%;border-collapse:collapse;font-size:.9rem;margin-top:.75rem}th,td{text-align:left;padding:.65rem;border-bottom:1px solid #e2e8f0}th{background:#f1f5f9}"
        "code{background:#f1f5f9;padding:.15rem .4rem;border-radius:4px}a{color:#2563eb;text-decoration:none}</style></head><body>"
        "<div class='card'><h1>HV5 Research Engine — Macierz Topologii Sieci (v1.0.0)</h1>"
        f"<p>Problem: <b>{prob}</b> | Rozmiar grafow: <b>n={base_cfg['vertices']}</b> | Pula na topologie: <b>{base_cfg['test_graphs']} grafow</b>.</p>"
        f"<div class='grid'>{''.join(cards)}</div></div>"
        "<div class='card'><h2>Porownanie pozycji i wynikow w zaleznosci od struktury grafu</h2>"
        f"<table><thead><tr><th>Algorytm</th>{headers}</tr></thead><tbody>{''.join(matrix_rows)}</tbody></table></div>"
        "</body></html>"
    )
    (out / "topology_matrix_report.html").write_text(doc, encoding="utf-8")
