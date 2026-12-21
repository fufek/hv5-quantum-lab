from collections import deque
import json
from pathlib import Path
from .graph import Graph, load_any_graph
from .solver import solve_custom_graph

def analyze_graph_profile(g: Graph) -> dict:
    n = g.n
    m = len(g.edges)
    max_e = n * (n - 1) / 2 if n > 1 else 1.0
    density = round(m / max_e, 4) if n > 1 else 0.0
    adj_sets = [set() for _ in range(n)]
    for u, v, _ in g.edges:
        adj_sets[u].add(v)
        adj_sets[v].add(u)
    degs = [len(s) for s in adj_sets]
    avg_deg = round(sum(degs) / n, 2) if n else 0.0
    max_deg = max(degs) if degs else 0
    # Test dwudzielnosci BFS
    color = [-1] * n
    is_bip = True
    for s in range(n):
        if color[s] != -1: continue
        color[s] = 0
        q = deque([s])
        while q:
            u = q.popleft()
            for v in adj_sets[u]:
                if color[v] == -1:
                    color[v] = 1 - color[u]
                    q.append(v)
                elif color[v] == color[u]:
                    is_bip = False
    # Lokalny wspolczynnik gronowania (clustering)
    clust_sum = 0.0
    sample_nodes = range(n) if n <= 400 else [int(i * (n / 400)) for i in range(400)]
    for u in sample_nodes:
        k = len(adj_sets[u])
        if k >= 2:
            nb = adj_sets[u]
            links = sum(1 for a in nb for b in nb if a < b and b in adj_sets[a])
            clust_sum += (2.0 * links) / (k * (k - 1))
    clustering = round(clust_sum / max(1, len(sample_nodes)), 4) if n else 0.0

    if is_bip:
        topo = "bipartite"
        rec = [{"algorithm": "greedy", "params": {"randomized": False}}, {"algorithm": "local_search", "params": {"restarts": 2, "strategy": "first"}}]
        reason = "Graf dwudzielny — algorytm zachlanny/lokalny gwarantuje 100% optimum w czasie liniowym."
    elif density >= 0.35 or n >= 500:
        topo = "dense_or_large"
        rec = [{"algorithm": "tabu_search", "params": {"steps": 400, "tenure": 10}}, {"algorithm": "simulated_annealing", "params": {"steps": 1200}}]
        reason = "Wysoka gestosc lub duza skala (n>=500) — Tabu Search + Simulated Annealing zapewniaja najszybsza zbieznosc O(1)."
    elif clustering >= 0.25:
        topo = "clustered_small_world"
        rec = [{"algorithm": "variable_neighborhood_search", "params": {}}, {"algorithm": "scatter_search", "params": {"ref_size": 8, "iterations": 12}}]
        reason = "Silne klastry lokalne — VNS oraz Scatter Search najskuteczniej przeskakuja bariery pomiedzy modulami."
    else:
        topo = "sparse_general"
        rec = [{"algorithm": "variable_neighborhood_search", "params": {}}, {"algorithm": "tabu_search", "params": {"steps": 250, "tenure": 7}}, {"algorithm": "memetic_algorithm", "params": {"pop_size": 12, "generations": 15}}]
        reason = "Rzadka siec ogolna — portfel VNS + Tabu + Memetic maksymalizuje szanse na globalne optimum."

    return {
        "vertices": n, "edges": m, "density": density,
        "avg_degree": avg_deg, "max_degree": max_deg,
        "clustering": clustering, "is_bipartite": is_bip,
        "topology_class": topo, "recommended_candidates": rec, "rationale": reason
    }

def export_qubo_and_lp(g: Graph, out_dir: str, problem: str = "max_cut") -> dict:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    qubo_path = out / "problem.qubo"
    lp_path = out / "problem.lp"

    # 1. Eksport QUBO (format D-Wave / Qiskit: i j weight)
    q_diag = [0.0] * g.n
    q_off = {}
    if problem == "max_cut":
        for u, v, w in g.edges:
            q_diag[u] -= w
            q_diag[v] -= w
            a, b = min(u, v), max(u, v)
            q_off[(a, b)] = q_off.get((a, b), 0.0) + 2.0 * w
    else:
        for i in range(g.n): q_diag[i] = -1.0
        for u, v, w in g.edges:
            a, b = min(u, v), max(u, v)
            q_off[(a, b)] = q_off.get((a, b), 0.0) + 2.0 * w
    qlines = [f"p qubo 0 {g.n} {sum(1 for x in q_diag if x != 0)} {len(q_off)}"]
    for i, val in enumerate(q_diag):
        if val != 0: qlines.append(f"{i} {i} {val}")
    for (u, v), val in sorted(q_off.items()):
        qlines.append(f"{u} {v} {val}")
    qubo_path.write_text(chr(10).join(qlines) + chr(10), encoding="utf-8")

    # 2. Eksport LP (format CPLEX / HiGHS / SCIP)
    lp_lines = ["Maximize"]
    if problem == "max_cut":
        obj = " + ".join(f"{w} y_{min(u,v)}_{max(u,v)}" for u, v, w in g.edges) or "0 x_0"
        lp_lines.append("  obj: " + obj)
        lp_lines.append("Subject To")
        for idx, (u, v, _) in enumerate(g.edges):
            a, b = min(u, v), max(u, v)
            lp_lines.append(f"  c1_{idx}: y_{a}_{b} - x_{a} - x_{b} <= 0")
            lp_lines.append(f"  c2_{idx}: y_{a}_{b} + x_{a} + x_{b} <= 2")
        lp_lines.append("Binary")
        lp_lines.append("  " + " ".join([f"x_{i}" for i in range(g.n)] + [f"y_{min(u,v)}_{max(u,v)}" for u, v, _ in g.edges]))
    else:
        lp_lines.append("  obj: " + (" + ".join(f"x_{i}" for i in range(g.n)) or "0 x_0"))
        lp_lines.append("Subject To")
        for idx, (u, v, _) in enumerate(g.edges):
            lp_lines.append(f"  e_{idx}: x_{u} + x_{v} <= 1")
        lp_lines.append("Binary")
        lp_lines.append("  " + " ".join(f"x_{i}" for i in range(g.n)))
    lp_lines.append("End")
    lp_path.write_text(chr(10).join(lp_lines) + chr(10), encoding="utf-8")
    return {"qubo": str(qubo_path), "lp": str(lp_path)}

def auto_select_solve(filepath: str, out_dir: str, problem: str = "max_cut", verify_exact: bool = True) -> dict:
    g = load_any_graph(filepath)
    prof = analyze_graph_profile(g)
    exports = export_qubo_and_lp(g, out_dir, problem=problem)
    print(f"[Meta-Solver] Profil grafu: klasa={prof['topology_class']}, n={prof['vertices']}, m={prof['edges']}, gestosc={prof['density']}, gronowanie={prof['clustering']}, dwudzielny={prof['is_bipartite']}", flush=True)
    print(f"[Meta-Solver] Decyzja: {prof['rationale']}", flush=True)
    print(f"[Export QUBO/LP] Zapisano modele dla solverow kwantowych i MIP: {exports['qubo']} | {exports['lp']}", flush=True)
    cfg = {"seed": 42, "problem": problem, "exact_max_vertices": 16, "initial_candidates": prof["recommended_candidates"]}
    res = solve_custom_graph(filepath, cfg, out_dir, verify_exact=verify_exact)
    res["profile"] = prof
    res["exports"] = exports
    Path(out_dir, "meta_select_report.json").write_text(json.dumps(res, indent=2) + chr(10), encoding="utf-8")
    return res
