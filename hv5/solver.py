import json
from pathlib import Path
from .graph import load_any_graph
from .research import run_candidate
from .algorithms import exact_optimum

def solve_custom_graph(
    graph_path: str,
    cfg: dict,
    output_dir: str,
    verify_exact: bool = False,
) -> dict:
    """Rozwiązuje pojedynczy graf z pliku (.gset / .edges / .txt) z użyciem profilu lub puli algorytmów."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    graph = load_any_graph(graph_path)
    problem = cfg.get("problem", "max_cut")
    seed = int(cfg.get("seed", 42))
    candidates = cfg.get("initial_candidates", [{"algorithm": "tabu_search", "params": {"steps": 300, "tenure": 6}}])

    runs = []
    best_asg = None
    best_score = -10**18
    best_cand = None

    for idx, cand in enumerate(candidates):
        asg = run_candidate(graph, cand, seed + idx, problem=problem)
        sc = graph.evaluate_objective(asg, problem)
        runs.append({
            "algorithm": cand["algorithm"],
            "params": cand.get("params", {}),
            "score": sc,
        })
        if sc > best_score:
            best_score = sc
            best_asg = asg
            best_cand = cand

    runs.sort(key=lambda r: -r["score"])

    opt_val = None
    if verify_exact and graph.n <= int(cfg.get("exact_max_vertices", 16)):
        opt_val, _ = exact_optimum(graph, problem)

    # Interpretacja dziedziny rozwiązania
    domain_summary = {}
    if problem == "max_cut":
        domain_summary["partition_0_size"] = best_asg.count(0)
        domain_summary["partition_1_size"] = best_asg.count(1)
    elif problem == "mis":
        selected_nodes = [i for i, val in enumerate(best_asg) if val == 1]
        domain_summary["independent_set_size"] = len(selected_nodes)
        domain_summary["selected_vertices_1based"] = [i + 1 for i in selected_nodes]
    elif problem == "coloring":
        domain_summary["colors_used"] = len(set(best_asg))

    result = {
        "version": "1.0.0",
        "source_file": str(graph_path),
        "vertices": graph.n,
        "edges": len(graph.edges),
        "density": round(graph.density, 4),
        "problem": problem,
        "best_algorithm": best_cand,
        "best_score": best_score,
        "exact_optimum": opt_val,
        "approximation_ratio": round(best_score / opt_val, 5) if (opt_val and opt_val > 0) else None,
        "domain_summary": domain_summary,
        "all_candidates_ranking": runs,
        "assignment": best_asg,
    }

    (out / "custom_solve_result.json").write_text(json.dumps(result, indent=2) + chr(10), encoding="utf-8")
    return result
