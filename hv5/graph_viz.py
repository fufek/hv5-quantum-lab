import html
import math
from pathlib import Path

PALETTE = [
    "#2563eb", "#dc2626", "#16a34a", "#d97706", "#7c3aed",
    "#0891b2", "#db2777", "#4f46e5", "#65a30d", "#ea580c",
]

def render_solution_graph_svg(graph, assignment: list[int], problem: str = "max_cut", title: str = "", size: int = 560) -> str:
    n = graph.n
    cx, cy = size / 2, size / 2 + 12
    radius = size * 0.37
    coords = []
    for i in range(n):
        angle = -math.pi / 2 + (2 * math.pi * i) / max(1, n)
        coords.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))

    edges_svg = []
    for u, v, w in graph.edges:
        x1, y1 = coords[u]
        x2, y2 = coords[v]
        if problem == "max_cut":
            is_cut = assignment[u] != assignment[v]
            col = "#16a34a" if is_cut else "#cbd5e1"
            sw = "2.2" if is_cut else "1.1"
            dash = "" if is_cut else "stroke-dasharray='4,3'"
        elif problem == "mis":
            both_in = (assignment[u] == 1 and assignment[v] == 1)
            touches_in = (assignment[u] == 1 or assignment[v] == 1)
            col = "#dc2626" if both_in else ("#93c5fd" if touches_in else "#e2e8f0")
            sw = "2.6" if both_in else "1.3"
            dash = "" if both_in else "stroke-dasharray='3,3'"
        else:
            conflict = assignment[u] == assignment[v]
            col = "#dc2626" if conflict else "#cbd5e1"
            sw = "2.5" if conflict else "1.2"
            dash = ""
        edges_svg.append(
            f"<line x1='{x1:.1f}' y1='{y1:.1f}' x2='{x2:.1f}' y2='{y2:.1f}' stroke='{col}' stroke-width='{sw}' {dash}>"
            f"<title>Krawedz ({u}, {v}), waga={w}</title></line>"
        )

    nodes_svg = []
    for i, (x, y) in enumerate(coords):
        val = assignment[i]
        if problem == "mis":
            fill = "#16a34a" if val == 1 else "#94a3b8"
            r_node = 15 if val == 1 else 11
            lbl = f"{i}" if val == 1 else f"{i}"
        else:
            fill = PALETTE[val % len(PALETTE)]
            r_node = 14
            lbl = f"{i}"
        nodes_svg.append(
            f"<g><circle cx='{x:.1f}' cy='{y:.1f}' r='{r_node}' fill='{fill}' stroke='#ffffff' stroke-width='2'>"
            f"<title>Wierzcholek {i}: przypisanie={val}</title></circle>"
            f"<text x='{x:.1f}' y='{y + 4:.1f}' font-size='11' font-weight='700' text-anchor='middle' fill='#ffffff'>{lbl}</text></g>"
        )

    legend = {
        "max_cut": "Zielone krawedzie = przeciete (wliczone do wyniku) | Kolory wezlow = partycja 0 / 1",
        "mis": "Zielone duze wezly = w zbiorze niezaleznym (1) | Szare = poza zbiorem (0)",
        "coloring": "Kolory wezlow = przypisane barwy | Czerwone krawedzie = konflikty",
    }.get(problem, "")

    hdr = html.escape(title or f"Wizualizacja rozwiazania ({problem.upper()}, n={n}, m={len(graph.edges)})")
    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {size} {size + 28}' width='100%' "
        f"style='max-width:{size}px;background:#ffffff;border:1px solid #e2e8f0;border-radius:10px;font-family:sans-serif'>"
        f"<text x='{size/2:.1f}' y='22' font-size='13.5' font-weight='700' text-anchor='middle' fill='#0f172a'>{hdr}</text>"
        f"{''.join(edges_svg)}{''.join(nodes_svg)}"
        f"<text x='{size/2:.1f}' y='{size + 18}' font-size='11' text-anchor='middle' fill='#64748b'>{html.escape(legend)}</text>"
        f"</svg>"
    )

def write_solution_graph_html(out_dir: Path, graph, result: dict) -> None:
    best = result["best"]
    svg = render_solution_graph_svg(
        graph,
        best["assignment"],
        problem=result["problem"],
        title=f"{Path(result['file']).name} | {best['algorithm']} -> wynik={best['score']}",
    )
    (out_dir / "solution_graph.svg").write_text(svg, encoding="utf-8")
    rows = "".join(
        f"<tr><td><code>{html.escape(r['algorithm'])}</code></td><td><b>{r['score']}</b></td><td>{r['time_ms']} ms</td></tr>"
        for r in result["all_results"]
    )
    doc = (
        "<!DOCTYPE html><html lang='pl'><head><meta charset='utf-8'><title>HV5 Graph Solution</title>"
        "<style>body{font-family:sans-serif;max-width:760px;margin:2rem auto;padding:0 1rem;background:#f8fafc;color:#1e293b}"
        ".card{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:1.25rem;margin-bottom:1.25rem;text-align:center}"
        "table{width:100%;border-collapse:collapse;text-align:left;margin-top:.75rem}th,td{padding:.5rem;border-bottom:1px solid #e2e8f0}</style></head><body>"
        f"<div class='card'><h2>HV5 Graph Visualizer — {html.escape(result['problem'].upper())}</h2>{svg}</div>"
        f"<div class='card'><h3>Porownanie algorytmow na tym grafie</h3><table><thead><tr><th>Algorytm</th><th>Wynik</th><th>Czas</th></tr></thead><tbody>{rows}</tbody></table></div></body></html>"
    )
    (out_dir / "solution_graph.html").write_text(doc, encoding="utf-8")

def render_graph_solution_svg(graph_or_path, assignment: list[int], problem: str = "max_cut", output_path: str = "", size: int = 560) -> str:
    if isinstance(graph_or_path, (str, Path)):
        from .graph import load_any_graph
        g = load_any_graph(str(graph_or_path))
    else:
        g = graph_or_path
    svg = render_solution_graph_svg(g, assignment, problem=problem, title=Path(output_path).stem if output_path else "", size=size)
    if output_path:
        Path(output_path).write_text(svg, encoding="utf-8")
    return svg


def _inject_interactive_inspector(html_str: str, graph, assignment: list[int], problem: str) -> str:
    if graph.n > 120:
        return html_str
    edges_js = [[u, v, w] for u, v, w in graph.edges]
    asg_js = list(assignment)
    widget = f"""<div id="hv5-inspector" style="max-width:860px;margin:1rem auto;padding:1rem 1.2rem;background:#f8fafc;border:1px solid #cbd5e1;border-radius:10px;font-family:system-ui,sans-serif"><div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:.5rem"><div><strong style="color:#0f172a">Interaktywny Inspektor Rozwiazania (Kliknij dowolny wierzcholek na grafie):</strong><div id="hv5-stat" style="margin-top:.3rem;font-size:.95rem;color:#1e3a8a;font-weight:600"></div></div><button id="hv5-reset" style="background:#2563eb;color:#fff;border:none;padding:.5rem .9rem;border-radius:6px;font-weight:600;cursor:pointer">Resetuj rozwiazanie</button></div></div><script>(function(){{const n={graph.n},edges={edges_js},prob="{problem}",orig={asg_js};let cur=[...orig];const pal=["#2563eb","#10b981","#f59e0b","#ef4444","#8b5cf6","#06b6d4","#ec4899"];function evalObj(a){{if(prob==="max_cut"){{let s=0;for(const [u,v,w] of edges)if(a[u]!==a[v])s+=w;return s;}}if(prob==="mis"){{let s=0,pen=0;for(let i=0;i<n;i++)if(a[i]===1)s++;for(const [u,v] of edges)if(a[u]===1&&a[v]===1)pen+=10;return s-pen;}}let c=0,used=new Set(a);for(const [u,v] of edges)if(a[u]===a[v])c+=5;return n-used.size-c;}}const baseScore=evalObj(orig);function refresh(){{const sc=evalObj(cur),d=sc-baseScore,sign=d>=0?"+":"";document.getElementById("hv5-stat").textContent=`Aktualny wynik: ${{sc}} (zmiana delta: ${{sign}}${{d}} | oryg. algorytm: ${{baseScore}})`;document.querySelectorAll("svg circle").forEach((c,idx)=>{{if(idx<n){{c.style.cursor="pointer";c.setAttribute("fill",pal[cur[idx]%pal.length]);c.onclick=()=>{{const mod=prob==="coloring"?Math.max(3,Math.max(...cur)+2):2;cur[idx]=(cur[idx]+1)%mod;refresh();}};}}}});}}document.getElementById("hv5-reset").onclick=()=>{{cur=[...orig];refresh();}};refresh();}})();</script>"""
    return html_str.replace("</body>", widget + chr(10) + "</body>") if "</body>" in html_str else html_str + widget

def render_solution_html(graph, assignment, problem="max_cut", title="Solution"):
    return _inject_interactive_inspector(render_solution_graph_svg(graph, assignment, problem=problem, title=title), graph, assignment, problem)
