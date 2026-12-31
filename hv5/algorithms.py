from __future__ import annotations
import math
import random
import time
from collections.abc import Callable, Sequence


def _validated_max_cut_start(graph, assignment):
    if assignment is None:
        return None
    cur = list(assignment)
    if len(cur) != graph.n:
        raise ValueError("Initial assignment length must equal vertex count")
    if any(type(x) is not int or x not in (0, 1) for x in cur):
        raise ValueError("Max-Cut initial assignment must contain only integer 0/1 values")
    return cur


def _notify_progress(callback, started_at, step, best_val):
    if callback is not None:
        callback({"step": step, "elapsed_ms": (time.perf_counter() - started_at) * 1000.0, "best_score": best_val})

def _max_colors(graph) -> int:
    if graph.n <= 1:
        return 1
    max_deg = max((len(nb) for nb in graph.adjacency), default=0)
    return max(2, max_deg + 1)

def _delta_change(graph, cur: list[int], v: int, new_val: int, problem: str) -> int:
    old_val = cur[v]
    if old_val == new_val:
        return 0
    adj = graph.adjacency[v]
    if problem == "max_cut":
        return sum(w if cur[u] == old_val else -w for u, w in adj)
    elif problem == "mis":
        penalty = graph.n * 10
        conflicts = sum(1 for u, _ in adj if cur[u] == 1)
        return (1 - penalty * conflicts) if new_val == 1 else (-1 + penalty * conflicts)
    elif problem == "coloring":
        penalty = graph.n * 10
        old_conf = sum(1 for u, _ in adj if cur[u] == old_val)
        new_conf = sum(1 for u, _ in adj if cur[u] == new_val)
        old_colors = len(set(cur))
        cur[v] = new_val
        new_colors = len(set(cur))
        cur[v] = old_val
        return (old_colors - new_colors) + penalty * (old_conf - new_conf)
    raise ValueError(f"Unknown problem: {problem}")

def _candidate_moves(cur: list[int], v: int, problem: str, k_max: int) -> list[int]:
    if problem in ("max_cut", "mis"):
        return [cur[v] ^ 1]
    elif problem == "coloring":
        used = set(cur)
        limit = min(k_max, max(used, default=0) + 2)
        return [c for c in range(limit) if c != cur[v]]
    raise ValueError(f"Unknown problem: {problem}")

def _random_domain_val(rng: random.Random, problem: str, k_max: int) -> int:
    return rng.randrange(2) if problem in ("max_cut", "mis") else rng.randrange(k_max)

def greedy(graph, randomized: bool = False, problem: str = "max_cut", seed: int = 0) -> list[int]:
    rng = random.Random(seed)
    adj = graph.adjacency
    order = list(range(graph.n))

    if problem == "mis":
        order.sort(key=lambda u: (len(adj[u]), rng.random() if randomized else u))
        asg = [0] * graph.n
        for v in order:
            if all(asg[nb] == 0 for nb, _ in adj[v]):
                asg[v] = 1
        return asg

    if problem == "coloring":
        order.sort(key=lambda u: (-len(adj[u]), rng.random() if randomized else u))
        asg = [-1] * graph.n
        for v in order:
            used_nb = {asg[nb] for nb, _ in adj[v] if asg[nb] != -1}
            c = 0
            while c in used_nb:
                c += 1
            asg[v] = c
        return asg

    if randomized:
        rng.shuffle(order)
    asg = [-1] * graph.n
    for v in order:
        g1 = sum(w for nb, w in adj[v] if asg[nb] == 0)
        g0 = sum(w for nb, w in adj[v] if asg[nb] == 1)
        asg[v] = rng.randrange(2) if (g1 == g0 and randomized) else (1 if g1 > g0 else 0)
    return asg

def _fast_local_search_max_cut(graph, restarts: int, strategy: str, rng: random.Random) -> list[int]:
    adj = graph.adjacency
    n = graph.n
    best, best_val = None, -10**18
    for _ in range(restarts):
        cur = [rng.randrange(2) for _ in range(n)]
        val = graph.cut_value(cur)
        deltas = [sum(w if cur[u] == cur[v] else -w for u, w in adj[v]) for v in range(n)]
        while True:
            improved = False
            if strategy == "first":
                order = list(range(n))
                rng.shuffle(order)
                for v in order:
                    d = deltas[v]
                    if d > 0:
                        cur[v] ^= 1
                        val += d
                        deltas[v] = -d
                        for u, w in adj[v]:
                            deltas[u] += (2 * w if cur[u] == cur[v] else -2 * w)
                        improved = True
                        break
            else:
                best_d, best_v = 0, -1
                for v in range(n):
                    if deltas[v] > best_d:
                        best_d, best_v = deltas[v], v
                if best_v != -1:
                    cur[best_v] ^= 1
                    val += best_d
                    deltas[best_v] = -best_d
                    for u, w in adj[best_v]:
                        deltas[u] += (2 * w if cur[u] == cur[best_v] else -2 * w)
                    improved = True
            if not improved:
                break
        if val > best_val:
            best, best_val = cur, val
    return best

def local_search(graph, restarts: int = 4, strategy: str = "first", problem: str = "max_cut", seed: int = 0) -> list[int]:
    rng = random.Random(seed)
    if problem == "max_cut":
        return _fast_local_search_max_cut(graph, restarts, strategy, rng)

    k_max = _max_colors(graph)
    best, best_val = None, -10**18
    for _ in range(restarts):
        if problem == "mis":
            cur = [0] * graph.n
        elif problem == "coloring":
            cur = greedy(graph, randomized=True, problem="coloring", seed=rng.randrange(10**9))
        else:
            cur = [_random_domain_val(rng, problem, k_max) for _ in range(graph.n)]
        val = graph.evaluate_objective(cur, problem)
        while True:
            improved, best_d, best_v, best_nv = False, 0, -1, -1
            order = list(range(graph.n))
            rng.shuffle(order)
            for v in order:
                for nv in _candidate_moves(cur, v, problem, k_max):
                    d = _delta_change(graph, cur, v, nv, problem)
                    if d > 0:
                        if strategy == "first":
                            cur[v] = nv
                            val += d
                            improved = True
                            break
                        elif d > best_d:
                            best_d, best_v, best_nv = d, v, nv
                if improved and strategy == "first":
                    break
            if strategy == "best" and best_v != -1:
                cur[best_v] = best_nv
                val += best_d
                improved = True
            if not improved:
                break
        if val > best_val:
            best, best_val = cur, val
    return best

def random_search(graph, trials: int = 100, problem: str = "max_cut", seed: int = 0) -> list[int]:
    rng = random.Random(seed)
    k_max = _max_colors(graph)
    best, best_val = None, -10**18
    for _ in range(trials):
        cand = [_random_domain_val(rng, problem, k_max) for _ in range(graph.n)]
        val = graph.evaluate_objective(cand, problem)
        if val > best_val:
            best, best_val = cand, val
    return best

def simulated_annealing(graph, steps: int = 500, t_start: float = 10.0, t_end: float = 0.01, problem: str = "max_cut", seed: int = 0) -> list[int]:
    rng = random.Random(seed)
    k_max = _max_colors(graph)
    if problem == "mis":
        cur = [0] * graph.n
    elif problem == "coloring":
        cur = greedy(graph, randomized=True, problem="coloring", seed=seed)
    else:
        cur = [_random_domain_val(rng, problem, k_max) for _ in range(graph.n)]
    val = graph.evaluate_objective(cur, problem)
    best, best_val = cur.copy(), val
    decay = (t_end / t_start) ** (1.0 / max(1, steps))
    temp = t_start
    for _ in range(steps):
        v = rng.randrange(graph.n)
        moves = _candidate_moves(cur, v, problem, k_max)
        if not moves:
            continue
        nv = rng.choice(moves)
        d = _delta_change(graph, cur, v, nv, problem)
        if d > 0 or rng.random() < math.exp(max(-50.0, d / temp)):
            cur[v] = nv
            val += d
            if val > best_val:
                best_val, best = val, cur.copy()
        temp *= decay
    return best

def _fast_tabu_max_cut(graph, steps: int, tenure: int, rng: random.Random, initial_assignment=None, progress_callback=None, started_at=None) -> list[int]:
    adj = graph.adjacency
    n = graph.n
    cur = initial_assignment.copy() if initial_assignment is not None else [rng.randrange(2) for _ in range(n)]
    val = graph.cut_value(cur)
    best, best_val = cur.copy(), val
    if started_at is not None:
        _notify_progress(progress_callback, started_at, 0, best_val)
    deltas = [sum(w if cur[u] == cur[v] else -w for u, w in adj[v]) for v in range(n)]
    tabu_until = {}
    for step in range(1, steps + 1):
        best_v, best_d = -1, -10**18
        for v in range(n):
            d = deltas[v]
            nv = cur[v] ^ 1
            is_tabu = step < tabu_until.get((v, nv), 0)
            if (not is_tabu or (val + d > best_val)) and d > best_d:
                best_d, best_v = d, v
        if best_v == -1:
            break
        old_c = cur[best_v]
        cur[best_v] ^= 1
        val += best_d
        tabu_until[(best_v, old_c)] = step + tenure
        deltas[best_v] = -best_d
        for u, w in adj[best_v]:
            deltas[u] += (2 * w if cur[u] == cur[best_v] else -2 * w)
        if val > best_val:
            best_val, best = val, cur.copy()
            if started_at is not None:
                _notify_progress(progress_callback, started_at, step, best_val)
    if started_at is not None:
        _notify_progress(progress_callback, started_at, steps, best_val)
    return best

def tabu_search(graph, steps: int = 200, tenure: int = 7, problem: str = "max_cut", seed: int = 0, initial_assignment: Sequence[int] | None = None, progress_callback: Callable[[dict], None] | None = None) -> list[int]:
    started_at = time.perf_counter() if progress_callback is not None else None
    initial = _validated_max_cut_start(graph, initial_assignment) if problem == "max_cut" else None
    if initial_assignment is not None and problem != "max_cut":
        raise ValueError("initial_assignment is currently supported only for max_cut")
    rng = random.Random(seed)
    if problem == "max_cut":
        return _fast_tabu_max_cut(graph, steps, tenure, rng, initial, progress_callback, started_at)

    k_max = _max_colors(graph)
    if problem == "mis":
        cur = [0] * graph.n
    elif problem == "coloring":
        cur = greedy(graph, randomized=True, problem="coloring", seed=seed)
    else:
        cur = [_random_domain_val(rng, problem, k_max) for _ in range(graph.n)]
    val = graph.evaluate_objective(cur, problem)
    best, best_val = cur.copy(), val
    tabu_until = {}
    for step in range(1, steps + 1):
        best_v, best_nv, best_d = -1, -1, -10**18
        order = list(range(graph.n))
        rng.shuffle(order)
        for v in order:
            for nv in _candidate_moves(cur, v, problem, k_max):
                d = _delta_change(graph, cur, v, nv, problem)
                is_tabu = step < tabu_until.get((v, nv), 0)
                if (not is_tabu or (val + d > best_val)) and d > best_d:
                    best_d, best_v, best_nv = d, v, nv
        if best_v == -1:
            break
        old_c = cur[best_v]
        cur[best_v] = best_nv
        val += best_d
        tabu_until[(best_v, old_c)] = step + tenure
        if val > best_val:
            best_val, best = val, cur.copy()
    return best

def _local_polish(graph, ind: list[int], problem: str, k_max: int, rng: random.Random) -> list[int]:
    cur = ind.copy()
    if problem == "max_cut":
        adj = graph.adjacency
        deltas = [sum(w if cur[u] == cur[v] else -w for u, w in adj[v]) for v in range(graph.n)]
        order = list(range(graph.n))
        rng.shuffle(order)
        for v in order:
            d = deltas[v]
            if d > 0:
                cur[v] ^= 1
                deltas[v] = -d
                for u, w in adj[v]:
                    deltas[u] += (2 * w if cur[u] == cur[v] else -2 * w)
        return cur

    order = list(range(graph.n))
    rng.shuffle(order)
    for v in order:
        for nv in _candidate_moves(cur, v, problem, k_max):
            if _delta_change(graph, cur, v, nv, problem) > 0:
                cur[v] = nv
                break
    return cur

def _run_evolution(graph, pop_size: int, generations: int, mutation_rate: float, memetic: bool, problem: str, seed: int) -> list[int]:
    rng = random.Random(seed)
    k_max = _max_colors(graph)
    pop = []
    for i in range(pop_size):
        if i == 0:
            ind = greedy(graph, randomized=False, problem=problem, seed=seed)
        elif problem == "coloring" and i < pop_size // 2:
            ind = greedy(graph, randomized=True, problem="coloring", seed=seed + i)
        else:
            ind = [_random_domain_val(rng, problem, k_max) for _ in range(graph.n)]
        if memetic:
            ind = _local_polish(graph, ind, problem, k_max, rng)
        pop.append(ind)

    scored = [(graph.evaluate_objective(ind, problem), ind) for ind in pop]
    scored.sort(key=lambda x: -x[0])
    best_val, best = scored[0][0], scored[0][1].copy()

    for _ in range(generations):
        next_pop = [scored[0][1].copy()]
        if pop_size > 1:
            next_pop.append(scored[1][1].copy())
        while len(next_pop) < pop_size:
            t1 = max(rng.sample(scored, min(3, pop_size)), key=lambda x: x[0])[1]
            t2 = max(rng.sample(scored, min(3, pop_size)), key=lambda x: x[0])[1]
            child = [t1[i] if rng.random() < 0.5 else t2[i] for i in range(graph.n)]
            for i in range(graph.n):
                if rng.random() < mutation_rate:
                    child[i] = _random_domain_val(rng, problem, k_max)
            if memetic:
                child = _local_polish(graph, child, problem, k_max, rng)
            next_pop.append(child)
        scored = [(graph.evaluate_objective(ind, problem), ind) for ind in next_pop]
        scored.sort(key=lambda x: -x[0])
        if scored[0][0] > best_val:
            best_val, best = scored[0][0], scored[0][1].copy()
    return best

def genetic_algorithm(graph, pop_size: int = 16, generations: int = 25, mutation_rate: float = 0.05, problem: str = "max_cut", seed: int = 0) -> list[int]:
    return _run_evolution(graph, pop_size, generations, mutation_rate, memetic=False, problem=problem, seed=seed)

def memetic_algorithm(graph, pop_size: int = 12, generations: int = 20, mutation_rate: float = 0.06, problem: str = "max_cut", seed: int = 0) -> list[int]:
    return _run_evolution(graph, pop_size, generations, mutation_rate, memetic=True, problem=problem, seed=seed)

def iterated_local_search(graph, iterations: int = 25, perturbation_strength: float = 0.15, problem: str = "max_cut", seed: int = 0) -> list[int]:
    rng = random.Random(seed)
    k_max = _max_colors(graph)
    n = graph.n
    k_flip = max(2, int(round(n * perturbation_strength)))
    cur = local_search(graph, restarts=1, strategy="first", problem=problem, seed=seed)
    cur_val = graph.evaluate_objective(cur, problem)
    best, best_val = cur.copy(), cur_val

    for _ in range(iterations):
        cand = cur.copy()
        for v in rng.sample(range(n), min(n, k_flip)):
            if problem in ("max_cut", "mis"):
                cand[v] ^= 1
            else:
                moves = _candidate_moves(cand, v, problem, k_max)
                if moves:
                    cand[v] = rng.choice(moves)
        cand = _local_polish(graph, cand, problem, k_max, rng)
        if problem == "max_cut":
            cand = _local_polish(graph, cand, problem, k_max, rng)
        cand_val = graph.evaluate_objective(cand, problem)
        if cand_val >= cur_val:
            cur, cur_val = cand, cand_val
            if cand_val > best_val:
                best, best_val = cand.copy(), cand_val
    return best

def exact_optimum(graph, problem: str = "max_cut") -> tuple[int, list[int]]:
    if graph.n == 0:
        return 0, []
    if problem == "max_cut":
        best_val, best_asg = -1, []
        for mask in range(1 << (graph.n - 1)):
            asg = [0] + [(mask >> i) & 1 for i in range(graph.n - 1)]
            val = graph.cut_value(asg)
            if val > best_val:
                best_val, best_asg = val, asg
        return best_val, best_asg
    elif problem == "mis":
        best_val, best_asg = -10**18, []
        for mask in range(1 << graph.n):
            asg = [(mask >> i) & 1 for i in range(graph.n)]
            val = graph.mis_value(asg)
            if val > best_val:
                best_val, best_asg = val, asg
        return best_val, best_asg
    elif problem == "coloring":
        adj = graph.adjacency
        n = graph.n
        best_k = [n + 1]
        best_asg = [list(range(n))]
        colors = [-1] * n
        order = sorted(range(n), key=lambda u: -len(adj[u]))

        def backtrack(idx: int, max_used: int):
            if max_used + 1 >= best_k[0]:
                return
            if idx == n:
                best_k[0] = max_used + 1
                best_asg[0] = colors.copy()
                return
            v = order[idx]
            forbidden = {colors[nb] for nb, _ in adj[v] if colors[nb] != -1}
            for c in range(min(n, max_used + 2)):
                if c not in forbidden:
                    colors[v] = c
                    backtrack(idx + 1, max(max_used, c))
                    colors[v] = -1

        backtrack(0, -1)
        return n - best_k[0] + 1, best_asg[0]
    raise ValueError(f"Unknown problem: {problem}")

def exact_max_cut(graph) -> tuple[int, list[int]]:
    return exact_optimum(graph, problem="max_cut")

def variable_neighborhood_search(graph, iterations: int = 30, k_max_neighbors: int = 4, problem: str = "max_cut", seed: int = 0, initial_assignment: Sequence[int] | None = None, progress_callback: Callable[[dict], None] | None = None) -> list[int]:
    """Variable Neighborhood Search; optional initial Max-Cut assignment and progress observer."""
    started_at = time.perf_counter() if progress_callback is not None else None
    initial = _validated_max_cut_start(graph, initial_assignment) if problem == "max_cut" else None
    if initial_assignment is not None and problem != "max_cut":
        raise ValueError("initial_assignment is currently supported only for max_cut")
    rng = random.Random(seed)
    k_colors = _max_colors(graph)
    n = graph.n
    cur = initial.copy() if initial is not None else local_search(graph, restarts=1, strategy="first", problem=problem, seed=seed)
    cur_val = graph.evaluate_objective(cur, problem)
    best, best_val = cur.copy(), cur_val
    if started_at is not None:
        _notify_progress(progress_callback, started_at, 0, best_val)

    for iteration in range(1, iterations + 1):
        k = 1
        while k <= k_max_neighbors:
            # Shaking w k-tym sasiedztwie (odwrocenie dokladnie k losowych wierzcholkow)
            cand = cur.copy()
            flip_count = min(n, max(1, int(round(k * max(1, n * 0.03)))))
            for v in rng.sample(range(n), flip_count):
                if problem in ("max_cut", "mis"):
                    cand[v] ^= 1
                else:
                    moves = _candidate_moves(cand, v, problem, k_colors)
                    if moves:
                        cand[v] = rng.choice(moves)

            # Lokalna poprawa
            cand = _local_polish(graph, cand, problem, k_colors, rng)
            if problem == "max_cut":
                cand = _local_polish(graph, cand, problem, k_colors, rng)
            cand_val = graph.evaluate_objective(cand, problem)

            if cand_val > cur_val:
                cur, cur_val = cand, cand_val
                if cand_val > best_val:
                    best, best_val = cand.copy(), cand_val
                    if started_at is not None:
                        _notify_progress(progress_callback, started_at, iteration, best_val)
                k = 1  # Powrot do najmniejszego sasiedztwa po sukcesie
            else:
                k += 1
    if started_at is not None:
        _notify_progress(progress_callback, started_at, iterations, best_val)
    return best

def grasp(graph, iterations: int = 20, alpha: float = 0.25, problem: str = "max_cut", seed: int = 0) -> list[int]:
    """Greedy Randomized Adaptive Search Procedure (GRASP) z lista RCL + lokalna poprawa O(1)."""
    rng = random.Random(seed)
    adj = graph.adjacency
    n = graph.n
    k_colors = _max_colors(graph)
    best, best_val = None, -10**18

    for it in range(iterations):
        if problem == "max_cut":
            asg = [-1] * n
            unassigned = set(range(n))
            # Konstrukcja zachlanno-losowa RCL
            first_v = rng.randrange(n)
            asg[first_v] = 0
            unassigned.remove(first_v)
            while unassigned:
                gains = []
                for v in unassigned:
                    g1 = sum(w for nb, w in adj[v] if asg[nb] == 0)
                    g0 = sum(w for nb, w in adj[v] if asg[nb] == 1)
                    gains.append((max(g1, g0), 1 if g1 > g0 else 0, v))
                gains.sort(key=lambda x: -x[0])
                max_g = gains[0][0]
                min_g = gains[-1][0]
                thresh = max_g - alpha * (max_g - min_g)
                rcl = [item for item in gains if item[0] >= thresh]
                _, side, chosen_v = rng.choice(rcl)
                asg[chosen_v] = side
                unassigned.remove(chosen_v)
            # Faza lokalnej poprawy O(1)
            deltas = [sum(w if asg[u] == asg[v] else -w for u, w in adj[v]) for v in range(n)]
            while True:
                improved = False
                for v in range(n):
                    d = deltas[v]
                    if d > 0:
                        asg[v] ^= 1
                        deltas[v] = -d
                        for u, w in adj[v]:
                            deltas[u] += (2 * w if asg[u] == asg[v] else -2 * w)
                        improved = True
                if not improved:
                    break
            val = graph.cut_value(asg)
        else:
            asg = greedy(graph, randomized=True, problem=problem, seed=seed + it)
            asg = _local_polish(graph, asg, problem, k_colors, rng)
            val = graph.evaluate_objective(asg, problem)

        if val > best_val:
            best, best_val = asg, val
    return best

def ant_colony_optimization(graph, ants: int = 16, iterations: int = 25, evaporation: float = 0.25, alpha: float = 1.0, beta: float = 1.5, problem: str = "max_cut", seed: int = 0) -> list[int]:
    """Ant Colony Optimization (ACO) z macierza feromonow i lokalnym wygladzaniem O(1)."""
    rng = random.Random(seed)
    adj = graph.adjacency
    n = graph.n
    k_colors = _max_colors(graph)
    if n == 0:
        return []

    if problem == "max_cut":
        tau = [1.0] * n
        eta = [max(1.0, float(sum(w for _, w in adj[v]))) for v in range(n)]
        best, best_val = None, -10**18
        for _ in range(iterations):
            ant_solutions = []
            for _ in range(ants):
                asg = []
                for v in range(n):
                    p1 = (tau[v] ** alpha) * (eta[v] ** beta)
                    p0 = ((2.0 - tau[v]) ** alpha) * (eta[v] ** beta)
                    prob1 = p1 / (p1 + p0) if (p1 + p0) > 0 else 0.5
                    asg.append(1 if rng.random() < prob1 else 0)
                if sum(asg) > n // 2:
                    asg = [1 - x for x in asg]
                asg = _local_polish(graph, asg, "max_cut", k_colors, rng)
                val = graph.cut_value(asg)
                ant_solutions.append((val, asg))
                if val > best_val:
                    best_val, best = val, asg.copy()
            ant_solutions.sort(key=lambda x: -x[0])
            for v in range(n):
                tau[v] = max(0.15, min(1.85, (1.0 - evaporation) * tau[v] + evaporation * 1.0))
            top_k = max(1, ants // 4)
            for rank_idx in range(top_k):
                _, top_asg = ant_solutions[rank_idx]
                deposit = (evaporation * 0.6) / (rank_idx + 1)
                for v in range(n):
                    delta_t = deposit if top_asg[v] == 1 else -deposit
                    tau[v] = max(0.15, min(1.85, tau[v] + delta_t))
        return best

    tau_bin = [1.0] * n
    best, best_val = None, -10**18
    for it in range(iterations):
        ant_solutions = []
        for a in range(ants):
            if problem == "mis":
                order = sorted(range(n), key=lambda v: -(tau_bin[v] ** alpha) * ((1.0 / (1.0 + len(adj[v]))) ** beta) * (0.7 + 0.6 * rng.random()))
                asg = [0] * n
                for v in order:
                    if all(asg[nb] == 0 for nb, _ in adj[v]):
                        asg[v] = 1
            else:
                order = sorted(range(n), key=lambda v: -(len(adj[v]) ** beta) * (0.7 + 0.6 * rng.random()))
                asg = [-1] * n
                for v in order:
                    used_nb = {asg[nb] for nb, _ in adj[v] if asg[nb] != -1}
                    c = 0
                    while c in used_nb:
                        c += 1
                    asg[v] = c
            asg = _local_polish(graph, asg, problem, k_colors, rng)
            val = graph.evaluate_objective(asg, problem)
            ant_solutions.append((val, asg))
            if val > best_val:
                best_val, best = val, asg.copy()
        ant_solutions.sort(key=lambda x: -x[0])
        for v in range(n):
            tau_bin[v] = max(0.1, (1.0 - evaporation) * tau_bin[v])
        if problem == "mis":
            for v in range(n):
                if ant_solutions[0][1][v] == 1:
                    tau_bin[v] = min(5.0, tau_bin[v] + evaporation * 2.0)
    return best

def scatter_search(graph: Graph, ref_size: int = 8, iterations: int = 12, problem: str = "max_cut", seed: int = 42) -> list[int]:
    rng = random.Random(seed)
    n = graph.n
    if n == 0: return []
    ref_size = max(4, ref_size)
    pool = []
    for i in range(ref_size * 2):
        cand = greedy(graph, randomized=True, problem=problem, seed=seed + i)
        cand = _local_polish(graph, cand, problem, _max_colors(graph) if problem == "coloring" else 2, rng)
        pool.append((graph.evaluate_objective(cand, problem), cand))
    pool.sort(key=lambda x: -x[0])
    ref_set = [pool[0][1]]
    for _, cand in pool[1:]:
        if len(ref_set) >= ref_size: break
        if all(sum(a != b for a, b in zip(cand, r)) >= max(1, n // 8) for r in ref_set):
            ref_set.append(cand)
    while len(ref_set) < min(ref_size, len(pool)):
        ref_set.append(pool[len(ref_set)][1])
    for it in range(iterations):
        new_cands = []
        for i in range(len(ref_set)):
            for j in range(i + 1, min(len(ref_set), i + 4)):
                p1, p2 = ref_set[i], ref_set[j]
                child = [p1[v] if rng.random() < 0.55 else p2[v] for v in range(n)]
                child = _local_polish(graph, child, problem, _max_colors(graph) if problem == "coloring" else 2, rng)
                new_cands.append((graph.evaluate_objective(child, problem), child))
        merged = [(graph.evaluate_objective(r, problem), r) for r in ref_set] + new_cands
        merged.sort(key=lambda x: -x[0])
        ref_set = [x[1] for x in merged[:ref_size]]
    return list(ref_set[0])

from .quantum_ising import parallel_tempering
