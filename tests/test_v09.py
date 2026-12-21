import json
import tempfile
import unittest
from pathlib import Path
from hv5.graph import random_graph, bipartite_graph
from hv5.algorithms import greedy, tabu_search, memetic_algorithm, exact_optimum
from hv5.tuner import run_autotune

class TestV09ColoringAndTuner(unittest.TestCase):
    def test_coloring_bipartite_and_random(self):
        # Graf dwudzielny jest zawsze 2-kolorowalny -> score = n - 2 + 1 = n - 1
        bip = bipartite_graph(10, 0.8, 1, 1, seed=5)
        opt, _ = exact_optimum(bip, "coloring")
        self.assertEqual(opt, 9)

        g = random_graph(12, 0.5, 1, 1, seed=9)
        opt_r, _ = exact_optimum(g, "coloring")
        asg = tabu_search(g, steps=150, tenure=5, problem="coloring", seed=1)
        sc = g.coloring_value(asg)
        self.assertGreater(sc, 0)
        self.assertLessEqual(sc, opt_r)

    def test_autotune_saves_profile(self):
        cfg = {
            "problem": "coloring", "graph_type": "erdos_renyi", "seed": 3,
            "vertices": 10, "edge_probability": 0.4, "weight_min": 1, "weight_max": 1,
            "train_graphs": 4, "test_graphs": 4, "challenge_graphs": 4, "exact_max_vertices": 12,
            "adaptive_rounds": 1, "workers": 1, "mutation_values": [1, 2], "memory_file": "mem.jsonl",
            "initial_candidates": [
                {"algorithm": "greedy", "params": {"randomized": False}},
                {"algorithm": "tabu_search", "params": {"steps": 80, "tenure": 4}}
            ]
        }
        with tempfile.TemporaryDirectory() as tmp:
            prof_path = Path(tmp) / "best_profile.json"
            res = run_autotune(cfg, tmp, str(prof_path))
            from hv5 import __version__; self.assertEqual(res["version"], __version__)
            self.assertTrue(prof_path.exists())
            saved = json.loads(prof_path.read_text(encoding="utf-8"))
            self.assertEqual(len(saved["initial_candidates"]), 1)
            self.assertEqual(saved["adaptive_rounds"], 0)

if __name__ == "__main__":
    unittest.main()
