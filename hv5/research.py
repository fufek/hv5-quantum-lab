from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from . import __version__
from .graph import make_graph
from .algorithms import (
    greedy,
    local_search,
    random_search,
    simulated_annealing,
    tabu_search,
    genetic_algorithm,
    memetic_algorithm,
    iterated_local_search, variable_neighborhood_search, grasp, ant_colony_optimization, scatter_search,
    exact_optimum,
)
from .viz import write_visual_artifacts

SPLIT_OFFSETS = {"train": 0, "test": 1_000_000, "challenge": 2_000_000}
EVAL_OFFSETS = {"train": 0, "test": 3_000_000, "challenge": 4_000_000}

def run_candidate(graph, candidate: dict, seed: int, problem: str = "max_cut") -> list[int]:
    name, params = candidate["algorithm"], candidate.get("params", {})
    if name == "greedy":
        return greedy(graph, seed=seed, problem=problem, **params)
    if name == "local_search":
        return local_search(graph, seed=seed, problem=problem, **params)
    if name == "random_search":
        return random_search(graph, seed=seed, problem=problem, **params)
    if name == "simulated_annealing":
        return simulated_annealing(graph, seed=seed, problem=problem, **params)
    if name == "tabu_search":
        return tabu_search(graph, seed=seed, problem=problem, **params)
    if name == "genetic_algorithm":
        return genetic_algorithm(graph, seed=seed, problem=problem, **params)
    if name == "memetic_algorithm":
        return memetic_algorithm(graph, seed=seed, problem=problem, **params)
    if name == "iterated_local_search":
        return iterated_local_search(graph, seed=seed, problem=problem, **params)
    if name == "variable_neighborhood_search": return variable_neighborhood_search(graph, seed=seed, problem=problem, **params)
    if name == "grasp": return grasp(graph, seed=seed, problem=problem, **params)
    if name == "scatter_search": return scatter_search(graph, ref_size=params.get("ref_size", 8), iterations=params.get("iterations", 12), problem=problem, seed=seed)
    if name == "ant_colony_optimization": return ant_colony_optimization(graph, seed=seed, problem=problem, **params)
    raise ValueError(f"Algorithm not allowed: {name}")

def graph_set(cfg: dict, split: str) -> list:
    gtype = cfg.get("graph_type", "erdos_renyi")
    return [
        make_graph(
            cfg["vertices"], cfg["edge_probability"],
            cfg["weight_min"], cfg["weight_max"],
            cfg["seed"] + SPLIT_OFFSETS[split] + i,
            graph_type=gtype,
        )
        for i in range(cfg[f"{split}_graphs"])
    ]

def _eval_one(args: tuple) -> dict:
    i, graph, candidate, seed, exact_lim, split, problem, inc_edges = args
    score = graph.evaluate_objective(run_candidate(graph, candidate, seed, problem), problem)
    opt = exact_optimum(graph, problem)[0] if graph.n <= exact_lim else None
    if opt is not None and score > opt:
        raise AssertionError(f"Score {score} exceeds optimum {opt}")
    row = {
        "split": split,
        "graph_index": i,
        "score": score,
        "optimum": opt,
        "approximation_ratio": (score / opt) if (opt is not None and opt > 0) else None,
    }
    if inc_edges:
        row["density"] = round(graph.density, 4)
        row["total_weight"] = sum(w for _, _, w in graph.edges)
        row["edges"] = [list(e) for e in graph.edges]
    return row

def evaluate(graphs: list, candidate: dict, cfg: dict, split: str, inc_edges: bool = False):
    problem = cfg.get("problem", "max_cut")
    tasks = [
        (i, g, candidate, cfg["seed"] + EVAL_OFFSETS[split] + i, cfg["exact_max_vertices"], split, problem, inc_edges)
        for i, g in enumerate(graphs)
    ]
    workers = int(cfg.get("workers", 1))
    if workers > 1 and len(tasks) > 1:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            rows = list(pool.map(_eval_one, tasks))
    else:
        rows = [_eval_one(t) for t in tasks]
    mean_s = sum(r["score"] for r in rows) / len(rows) if rows else 0.0
    ratios = [r["approximation_ratio"] for r in rows if r["approximation_ratio"] is not None]
    return mean_s, (sum(ratios) / len(ratios) if ratios else None), rows

def mutate(best: dict, values: list[int], rnd: int, seen: set[str]) -> list[dict]:
    name, params = best["algorithm"], dict(best.get("params", {}))
    props = []
    if name == "local_search":
        cur, strat = params.get("restarts", 4), params.get("strategy", "first")
        for v in sorted(set(values + [max(1, cur // 2), cur * 2])):
            props.append({"algorithm": "local_search", "params": {"restarts": v, "strategy": strategy if False else strat}})
        props.append({"algorithm": "local_search", "params": {"restarts": cur, "strategy": "best" if strat == "first" else "first"}})
        props.append({"algorithm": "iterated_local_search", "params": {"iterations": values[rnd % len(values)] * 8, "perturbation_strength": 0.12}})
        props.append({"algorithm": "tabu_search", "params": {"steps": values[rnd % len(values)] * 50, "tenure": 7}})
    elif name == "iterated_local_search":
        cur = params.get("iterations", 25)
        for it in sorted(set([v * 8 for v in values] + [max(5, cur // 2), cur * 2])):
            props.append({"algorithm": "iterated_local_search", "params": {"iterations": it, "perturbation_strength": params.get("perturbation_strength", 0.15)}})
        props.append({"algorithm": "tabu_search", "params": {"steps": values[rnd % len(values)] * 50, "tenure": 7}})
    elif name == "tabu_search":
        cur, ten = params.get("steps", 200), params.get("tenure", 7)
        for s in sorted(set([v * 50 for v in values] + [max(50, cur // 2), cur * 2])):
            props.append({"algorithm": "tabu_search", "params": {"steps": s, "tenure": ten}})
        props.append({"algorithm": "tabu_search", "params": {"steps": cur, "tenure": max(3, ten + 3)}})
        props.append({"algorithm": "memetic_algorithm", "params": {"pop_size": 12, "generations": 20}})
    elif name == "memetic_algorithm":
        gen = params.get("generations", 20)
        for g in sorted(set([v * 4 for v in values] + [max(5, gen // 2), gen * 2])):
            props.append({"algorithm": "memetic_algorithm", "params": {"pop_size": params.get("pop_size", 12), "generations": g}})
        props.append({"algorithm": "tabu_search", "params": {"steps": values[rnd % len(values)] * 50, "tenure": 7}})
    elif name == "genetic_algorithm":
        gen = params.get("generations", 25)
        for g in sorted(set([v * 5 for v in values] + [max(5, gen // 2), gen * 2])):
            props.append({"algorithm": "genetic_algorithm", "params": {"pop_size": params.get("pop_size", 16), "generations": g}})
        props.append({"algorithm": "memetic_algorithm", "params": {"pop_size": 12, "generations": 20}})
    elif name == "simulated_annealing":
        cur = params.get("steps", 500)
        for s in sorted(set([v * 50 for v in values] + [max(50, cur // 2), cur * 2])):
            props.append({"algorithm": "simulated_annealing", "params": {"steps": s}})
        props.append({"algorithm": "tabu_search", "params": {"steps": values[rnd % len(values)] * 50, "tenure": 7}})
    elif name == "random_search":
        cur = params.get("trials", 100)
        for t in sorted(set([v * 25 for v in values] + [max(10, cur // 2), cur * 2])):
            props.append({"algorithm": "random_search", "params": {"trials": t}})
        props.append({"algorithm": "local_search", "params": {"restarts": values[rnd % len(values)], "strategy": "first"}})
    else:
        props.append({"algorithm": "greedy", "params": {"randomized": True}})
        props.append({"algorithm": "iterated_local_search", "params": {"iterations": 25, "perturbation_strength": 0.15}})
    return [p for p in props if json.dumps(p, sort_keys=True) not in seen][:2]

def execute(cfg: dict, output: str) -> dict:
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    mem = out / cfg.get("memory_file", "memory.jsonl")
    if mem.exists():
        mem.unlink()

    train, test, challenge = (graph_set(cfg, s) for s in ("train", "test", "challenge"))
    pool = list(cfg["initial_candidates"])
    records, seen = [], set()

    for rnd in range(cfg["adaptive_rounds"] + 1):
        fresh = []
        for cand in pool:
            key = json.dumps(cand, sort_keys=True)
            if key in seen:
                continue
            seen.add(key)
            avg, ratio, rows = evaluate(train, cand, cfg, "train")
            rec = {
                "kind": "candidate_evaluation",
                "round": rnd,
                "candidate": cand,
                "mean_train_score": avg,
                "mean_train_ratio": ratio,
                "records": rows,
            }
            records.append(rec)
            fresh.append(rec)
            with mem.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, sort_keys=True) + chr(10))
        if not fresh:
            break
        ranked = sorted(
            [r for r in records if r["kind"] == "candidate_evaluation"],
            key=lambda r: (-r["mean_train_score"], r["candidate"]["algorithm"]),
        )
        pool = mutate(ranked[0]["candidate"], cfg["mutation_values"], rnd, seen)

    evals = [r for r in records if r["kind"] == "candidate_evaluation"]
    ranked = sorted(evals, key=lambda r: (-r["mean_train_score"], r["candidate"]["algorithm"]))
    selected, train_best = ranked[0]["candidate"], ranked[0]["mean_train_score"]

    test_mean, test_ratio, test_rows = evaluate(test, selected, cfg, "test")
    final_rec = {
        "kind": "final_test",
        "candidate": selected,
        "mean_test_score": test_mean,
        "mean_test_ratio": test_ratio,
        "records": test_rows,
    }
    records.append(final_rec)
    with mem.open("a", encoding="utf-8") as f:
        f.write(json.dumps(final_rec, sort_keys=True) + chr(10))

    _, _, crows = evaluate(challenge, selected, cfg, "challenge", inc_edges=True)
    comp = [r for r in crows if r["approximation_ratio"] is not None]
    worst = sorted(comp, key=lambda r: (r["approximation_ratio"], r["graph_index"]))[:5]

    (out / "counterexamples.json").write_text(
        json.dumps({"selected_candidate": selected, "worst_observed": worst}, indent=2) + chr(10),
        encoding="utf-8",
    )
    (out / "experiments.jsonl").write_text(
        "".join(json.dumps(r, sort_keys=True) + chr(10) for r in records),
        encoding="utf-8",
    )

    summary = {
        "version": __version__,
        "problem": cfg.get("problem", "max_cut"),
        "graph_type": cfg.get("graph_type", "erdos_renyi"),
        "selected_candidate": selected,
        "training_mean_score": train_best,
        "test_mean_score": test_mean,
        "test_mean_approximation_ratio": test_ratio,
        "adaptive_candidates_evaluated": len(evals),
        "challenge_instances": len(crows),
        "worst_observed_ratio": worst[0]["approximation_ratio"] if worst else None,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + chr(10), encoding="utf-8")
    write_visual_artifacts(out, summary, evals, crows, worst)
    return summary
