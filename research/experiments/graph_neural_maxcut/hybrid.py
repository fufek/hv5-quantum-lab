"""Experimental initial-state adapters for HV5 Max-Cut; not production replacements."""
import random
from hv5.algorithms import _local_polish, _max_colors, _candidate_moves

def vns(graph, start, iterations=30, k_max=4, seed=0):
    rng = random.Random(seed)
    n = graph.n
    cur = _local_polish(graph, list(start), "max_cut", 2, rng)
    cur_val = graph.cut_value(cur)
    best, best_val = cur.copy(), cur_val
    for _ in range(iterations):
        k = 1
        while k <= k_max:
            cand = cur.copy()
            count = min(n, max(1, int(round(k * max(1, n * .03)))))
            for v in rng.sample(range(n), count):
                cand[v] ^= 1
            cand = _local_polish(graph, cand, "max_cut", 2, rng)
            cand = _local_polish(graph, cand, "max_cut", 2, rng)
            val = graph.cut_value(cand)
            if val > cur_val:
                cur, cur_val = cand, val
                if val > best_val:
                    best, best_val = cand.copy(), val
                k = 1
            else:
                k += 1
    return best

def tabu(graph, start, steps=200, tenure=7):
    cur = list(start)
    val = graph.cut_value(cur)
    best, best_val = cur.copy(), val
    tabu_until = {}
    for step in range(1, steps + 1):
        moves = []
        for v in range(graph.n):
            d = sum(w if cur[u] == cur[v] else -w for u, w in graph.adjacency[v])
            nv = cur[v] ^ 1
            if step >= tabu_until.get((v, nv), 0) or val + d > best_val:
                moves.append((d, v))
        if not moves:
            break
        d, v = max(moves, key=lambda x: (x[0], -x[1]))
        old = cur[v]
        cur[v] ^= 1
        val += d
        tabu_until[(v, old)] = step + tenure
        if val > best_val:
            best, best_val = cur.copy(), val
    return best
