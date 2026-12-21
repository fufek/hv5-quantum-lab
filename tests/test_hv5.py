import tempfile
import unittest
from pathlib import Path
from hv5.graph import random_graph
from hv5.algorithms import (
    greedy, local_search, random_search, simulated_annealing,
    tabu_search, genetic_algorithm, exact_max_cut
)
from hv5.research import execute

class TestHV5(unittest.TestCase):
    def test_heuristics_bound(self):
        g = random_graph(10, 0.5, 1, 10, seed=123)
        opt, _ = exact_max_cut(g)
        for fn in (
            lambda x: greedy(x, randomized=False),
            lambda x: greedy(x, randomized=True, seed=1),
            lambda x: random_search(x, trials=40, seed=1),
            lambda x: local_search(x, restarts=3, strategy="first", seed=1),
            lambda x: local_search(x, restarts=3, strategy="best", seed=1),
            lambda x: simulated_annealing(x, steps=200, seed=1),
            lambda x: tabu_search(x, steps=150, tenure=4, seed=1),
            lambda x: genetic_algorithm(x, pop_size=16, generations=25, seed=1),
        ):
            self.assertLessEqual(g.cut_value(fn(g)), opt)

    def test_pipeline_visuals(self):
        cfg = {
            "seed": 10, "vertices": 8, "edge_probability": 0.5, "weight_min": 1, "weight_max": 5,
            "train_graphs": 4, "test_graphs": 4, "challenge_graphs": 8, "exact_max_vertices": 10,
            "adaptive_rounds": 1, "workers": 1, "mutation_values": [1, 2, 4], "memory_file": "mem.jsonl",
            "initial_candidates": [
                {"algorithm": "tabu_search", "params": {"steps": 80, "tenure": 3}},
                {"algorithm": "genetic_algorithm", "params": {"pop_size": 12, "generations": 15}},
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            res = execute(cfg, tmp)
            from hv5 import __version__; self.assertEqual(res["version"], __version__)
            for fn in ("report.html", "convergence.svg", "challenge_dist.svg", "summary.json"):
                self.assertTrue((Path(tmp) / fn).exists())

if __name__ == "__main__":
    unittest.main()
