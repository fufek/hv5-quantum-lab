import json
import math
from pathlib import Path
import random
import time
from .graph import Graph, load_any_graph

def generate_ising_lattice(dim: int = 2, side: int = 8, seed: int = 42, out_path: str = "data/ising_lattice.graphml") -> dict:
    rng = random.Random(seed)
    L = max(3, min(16, int(side)))
    edges = []
    if dim == 3:
        n = L * L * L
        def idx3(x, y, z): return ((x % L) * L + (y % L)) * L + (z % L)
        for x in range(L):
            for y in range(L):
                for z in range(L):
                    u = idx3(x, y, z)
                    for v in (idx3(x + 1, y, z), idx3(x, y + 1, z), idx3(x, y, z + 1)):
                        if u != v:
                            edges.append((min(u, v), max(u, v), rng.choice([-1, 1])))
    else:
        n = L * L
        def idx2(x, y): return (x % L) * L + (y % L)
        for x in range(L):
            for y in range(L):
                u = idx2(x, y)
                for v in (idx2(x + 1, y), idx2(x, y + 1)):
                    if u != v:
                        edges.append((min(u, v), max(u, v), rng.choice([-1, 1])))
    uniq = {}
    for u, v, w in edges:
        uniq[(u, v)] = w
    final_edges = [(u, v, w) for (u, v), w in sorted(uniq.items())]
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    xml = ["<?xml version='1.0' encoding='UTF-8'?>", "<graphml>", "<graph edgedefault='undirected'>"]
    xml += [f"<node id='n{i}'/>" for i in range(n)]
    xml += [f"<edge source='n{u}' target='n{v}'><data key='w'>{w}</data></edge>" for u, v, w in final_edges]
    xml += ["</graph>", "</graphml>"]
    out.write_text(chr(10).join(xml) + chr(10), encoding="utf-8")
    return {"path": str(out), "kind": f"ising_{dim}d", "vertices": n, "edges": len(final_edges)}

def parallel_tempering(g: Graph, steps: int = 400, replicas: int = 6, t_min: float = 0.25, t_max: float = 3.2, problem: str = "max_cut", seed: int = 42) -> list:
    rng = random.Random(seed)
    n = g.n
    if n == 0:
        return []
    adj = [[] for _ in range(n)]
    for u, v, w in g.edges:
        adj[u].append((v, w))
        adj[v].append((u, w))

    R = max(2, int(replicas))
    temps = [t_min * ((t_max / max(t_min, 1e-4)) ** (i / max(1, R - 1))) for i in range(R)]
    states = [[rng.randint(0, 1) for _ in range(n)] for _ in range(R)]

    def eval_state(st):
        return g.evaluate_objective(st, problem)

    scores = [eval_state(st) for st in states]
    best_idx = max(range(R), key=lambda i: scores[i])
    best_state = list(states[best_idx])
    best_score = scores[best_idx]

    sweeps = max(5, steps // max(1, R))
    for sw in range(sweeps):
        for r in range(R):
            st = states[r]
            T = temps[r]
            u = rng.randrange(n)
            if problem == "max_cut":
                old_b = st[u]
                new_b = 1 - old_b
                delta = 0
                for v, w in adj[u]:
                    delta += w if new_b != st[v] else -w
            else:
                st[u] = 1 - st[u]
                new_sc = eval_state(st)
                delta = new_sc - scores[r]
                st[u] = 1 - st[u]
            if delta >= 0 or rng.random() < math.exp(max(-40.0, delta / max(T, 1e-6))):
                st[u] = 1 - st[u]
                scores[r] += delta
                if scores[r] > best_score:
                    best_score = scores[r]
                    best_state = list(st)
        if sw % 4 == 0:
            for r in range(R - 1):
                d_beta = (1.0 / temps[r]) - (1.0 / temps[r + 1])
                d_e = scores[r + 1] - scores[r]
                if d_beta * d_e >= 0 or rng.random() < math.exp(max(-40.0, d_beta * d_e)):
                    states[r], states[r + 1] = states[r + 1], states[r]
                    scores[r], scores[r + 1] = scores[r + 1], scores[r]
    return best_state

def run_ising_quantum_lab(filepath: str, out_dir: str, problem: str = "max_cut") -> dict:
    g = load_any_graph(filepath)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    best_asg = parallel_tempering(g, steps=max(600, g.n * 12), replicas=8, problem=problem, seed=42)
    pt_score = g.evaluate_objective(best_asg, problem)
    pt_ms = round((time.perf_counter() - t0) * 1000, 2)

    temps = [0.3, 0.7, 1.2, 1.8, 2.5, 3.5]
    curve = []
    for T in temps:
        st = parallel_tempering(g, steps=240, replicas=4, t_min=T, t_max=T * 1.15, problem=problem, seed=int(T * 100))
        sc = g.evaluate_objective(st, problem)
        mag = round(abs(sum(1 if x == 1 else -1 for x in st)) / max(1, g.n), 3)
        e_spin = round(-sc / max(1, g.n), 3)
        curve.append({"temp": T, "score": sc, "energy_per_spin": e_spin, "magnetization": mag})

    res = {"file": filepath, "vertices": g.n, "edges": len(g.edges), "pt_score": pt_score, "pt_ms": pt_ms, "replicas": 8, "curve": curve}
    (out / "ising_quantum_report.json").write_text(json.dumps(res, indent=2) + chr(10), encoding="utf-8")
    return res

def generate_quantum_model(kind: str = "chimera", n: int = 64, seed: int = 42, out_path: str = "data/quantum_model.graphml") -> dict:
    rng = random.Random(seed)
    n = max(8, min(1000, int(n)))
    uniq = {}
    if kind == "chimera":
        cells = max(1, int(round((n / 8.0) ** 0.5)))
        total_n = cells * cells * 8
        for r in range(cells):
            for c in range(cells):
                base = (r * cells + c) * 8
                for i in range(4):
                    for j in range(4, 8):
                        uniq[(base + i, base + j)] = rng.choice([-1, 1])
                if r + 1 < cells:
                    down = ((r + 1) * cells + c) * 8
                    for i in range(4):
                        uniq[(base + i, down + i)] = rng.choice([-1, 1])
                if c + 1 < cells:
                    right = (r * cells + (c + 1)) * 8
                    for j in range(4, 8):
                        uniq[(base + j, right + j)] = rng.choice([-1, 1])
        n = total_n
    elif kind == "triangular_frustrated":
        L = max(4, int(round(n ** 0.5)))
        n = L * L
        def idx(x, y): return (x % L) * L + (y % L)
        for x in range(L):
            for y in range(L):
                u = idx(x, y)
                for v in (idx(x + 1, y), idx(x, y + 1), idx(x + 1, y + 1)):
                    if u != v:
                        uniq[(min(u, v), max(u, v))] = -1
    elif kind == "number_partitioning":
        n = max(8, min(120, n))
        nums = [rng.randint(1, 50) for _ in range(n)]
        for i in range(n):
            for j in range(i + 1, n):
                uniq[(i, j)] = -(nums[i] * nums[j])
    else:
        n = max(8, min(150, n))
        for i in range(n):
            for j in range(i + 1, n):
                uniq[(i, j)] = rng.choice([-1, 1])

    final_edges = [(u, v, w) for (u, v), w in sorted(uniq.items())]
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    xml = ["<?xml version='1.0' encoding='UTF-8'?>", "<graphml>", "<graph edgedefault='undirected'>"]
    xml += [f"<node id='n{i}'/>" for i in range(n)]
    xml += [f"<edge source='n{u}' target='n{v}'><data key='w'>{w}</data></edge>" for u, v, w in final_edges]
    xml += ["</graph>", "</graphml>"]
    out.write_text(chr(10).join(xml) + chr(10), encoding="utf-8")
    return {"path": str(out), "kind": kind, "vertices": n, "edges": len(final_edges)}
