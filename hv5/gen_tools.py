import json
from pathlib import Path
import random
import time
import zipfile
from .graph import Graph, random_graph, barabasi_albert_graph, bipartite_graph, load_any_graph
from .algorithms import tabu_search, simulated_annealing, variable_neighborhood_search

def generate_synthetic_file(kind: str = "small_world", n: int = 30, p: float = 0.25, seed: int = 42, out_path: str = "data/generated.graphml") -> dict:
    rng = random.Random(seed)
    n = max(6, min(2000, int(n)))
    p = max(0.05, min(0.95, float(p)))
    if kind in ("chimera", "sherrington_kirkpatrick", "triangular_frustrated", "number_partitioning"):
        from .quantum_ising import generate_quantum_model
        return generate_quantum_model(kind=kind, n=n, seed=seed, out_path=out_path)
    if kind in ("ising_2d", "ising_3d"):
        from .quantum_ising import generate_ising_lattice
        dim = 3 if kind == "ising_3d" else 2
        side = max(3, int(round(n ** (1.0 / dim))))
        return generate_ising_lattice(dim=dim, side=side, seed=seed, out_path=out_path)
    if kind == "erdos_renyi":
        g = random_graph(n, p, 1, 10, seed=seed)
    elif kind == "barabasi_albert":
        m_attach = max(1, min(n - 1, int(round(p * 6)) or 2))
        g = barabasi_albert_graph(n, m_attach, 1, 10, seed=seed)
    elif kind == "bipartite":
        g = bipartite_graph(n, p, 1, 10, seed=seed)
    else:
        k = max(2, min(n - 1, int(round(p * n)) // 2 * 2 or 4))
        edges = set()
        for i in range(n):
            for d in range(1, k // 2 + 1):
                j = (i + d) % n
                if rng.random() < 0.2:
                    j = rng.randrange(n)
                if i != j:
                    edges.add((min(i, j), max(i, j)))
        g = Graph(n=n, edges=[(u, v, rng.randint(1, 10)) for u, v in sorted(edges)])

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    xml = [
        "<?xml version='1.0' encoding='UTF-8'?>",
        "<graphml>",
        "<graph edgedefault='undirected'>",
    ]
    xml += [f"<node id='n{i}'/>" for i in range(g.n)]
    xml += [f"<edge source='n{u}' target='n{v}'><data key='w'>{w}</data></edge>" for u, v, w in g.edges]
    xml += ["</graph>", "</graphml>"]
    out.write_text(chr(10).join(xml) + chr(10), encoding="utf-8")
    return {"path": str(out), "kind": kind, "vertices": g.n, "edges": len(g.edges)}

def run_convergence_profile(filepath: str, out_dir: str, problem: str = "max_cut") -> dict:
    g = load_any_graph(filepath)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    budgets = [10, 30, 80, 180, 350, 600]
    series = {"tabu_search": [], "simulated_annealing": []}
    for b in budgets:
        t0 = time.perf_counter()
        s_ts = g.evaluate_objective(tabu_search(g, steps=b, tenure=7, problem=problem, seed=42), problem)
        dt_ts = round((time.perf_counter() - t0) * 1000, 2)
        t1 = time.perf_counter()
        s_sa = g.evaluate_objective(simulated_annealing(g, steps=b * 2, problem=problem, seed=42), problem)
        dt_sa = round((time.perf_counter() - t1) * 1000, 2)
        series["tabu_search"].append({"steps": b, "score": s_ts, "ms": dt_ts})
        series["simulated_annealing"].append({"steps": b * 2, "score": s_sa, "ms": dt_sa})
    res = {"file": filepath, "vertices": g.n, "edges": len(g.edges), "problem": problem, "budgets": budgets, "series": series}
    (out / "convergence_profile.json").write_text(json.dumps(res, indent=2) + chr(10), encoding="utf-8")
    return res

def build_research_zip(out_dir: str) -> Path:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    zpath = out / "hv5_research_bundle.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(out.rglob("*")):
            if f.is_file() and f.name != zpath.name:
                zf.write(f, arcname=f.relative_to(out))
    return zpath

def run_parameter_sweep(filepath: str, out_dir: str, problem: str = "max_cut") -> dict:
    g = load_any_graph(filepath)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    tenures = [3, 7, 15, 30]
    steps_list = [100, 300, 600]
    grid = []
    for ten in tenures:
        for st in steps_list:
            t0 = time.perf_counter()
            asg = tabu_search(g, steps=st, tenure=ten, problem=problem, seed=42)
            sc = g.evaluate_objective(asg, problem)
            ms = round((time.perf_counter() - t0) * 1000, 2)
            grid.append({"algorithm": "tabu_search", "tenure": ten, "steps": st, "score": sc, "time_ms": ms})
    grid.sort(key=lambda x: (-x["score"], x["time_ms"]))
    res = {"file": filepath, "vertices": g.n, "edges": len(g.edges), "problem": problem, "best": grid[0], "grid": grid}
    (out / "parameter_sweep.json").write_text(json.dumps(res, indent=2) + chr(10), encoding="utf-8")
    return res

def export_universal_tables(out_dir: str) -> dict:
    import csv
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    csv_path = out / "results_summary.csv"
    md_path = out / "results_report.md"
    rows = []
    if (out / "parameter_sweep.json").exists():
        d = json.loads((out / "parameter_sweep.json").read_text(encoding="utf-8"))
        for r in d.get("grid", []):
            rows.append({"Experiment": "ParameterSweep", "Item": f"tenure={r['tenure']},steps={r['steps']}", "Algorithm": r["algorithm"], "Score": r["score"], "Metric2": f"{r['time_ms']}ms"})
    if (out / "gset_benchmark.json").exists():
        for r in json.loads((out / "gset_benchmark.json").read_text(encoding="utf-8")):
            rows.append({"Experiment": r.get("source", "Benchmark"), "Item": r["instance"], "Algorithm": r["best_algorithm"], "Score": r["score"], "Metric2": f"ratio={r.get('ratio')}"})
    if (out / "head_to_head.json").exists():
        raw = json.loads((out / "head_to_head.json").read_text(encoding="utf-8"))
        rk = raw if isinstance(raw, list) else raw.get("ranking", [])
        for r in rk:
            rows.append({"Experiment": "HeadToHead", "Item": f"rank={r.get('rank','-')}", "Algorithm": r["algorithm"], "Score": round(r.get("mean_score", r.get("mean", 0)), 3), "Metric2": f"wins={r.get('wins',0)}"})
    if (out / "convergence_profile.json").exists():
        c = json.loads((out / "convergence_profile.json").read_text(encoding="utf-8"))
        for alg, pts in c.get("series", {}).items():
            rows.append({"Experiment": "Convergence", "Item": f"steps={pts[-1]['steps']}", "Algorithm": alg, "Score": pts[-1]["score"], "Metric2": f"{pts[-1]['ms']}ms"})
    if not rows:
        rows.append({"Experiment": "HV5", "Item": "NoData", "Algorithm": "-", "Score": 0, "Metric2": "-"})

    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["Experiment", "Item", "Algorithm", "Score", "Metric2"])
        w.writeheader()
        w.writerows(rows)

    md_lines = ["# HV5 Quantum Research Lab — Raport Tabelaryczny", "", "| Experiment | Item | Algorithm | Score | Metric2 |", "|---|---|---|---|---|"]
    for r in rows:
        md_lines.append(f"| {r['Experiment']} | {r['Item']} | `{r['Algorithm']}` | **{r['Score']}** | {r['Metric2']} |")
    md_path.write_text(chr(10).join(md_lines) + chr(10), encoding="utf-8")
    return {"csv": str(csv_path), "md": str(md_path), "rows": len(rows)}
