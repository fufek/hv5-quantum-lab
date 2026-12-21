import tempfile
import unittest
from pathlib import Path
from hv5.head2head import run_head_to_head

class TestHeadToHead(unittest.TestCase):
    def test_h2h_all_six(self):
        cfg = {
            "seed": 11, "vertices": 10, "edge_probability": 0.5, "weight_min": 1, "weight_max": 5,
            "train_graphs": 2, "test_graphs": 6, "challenge_graphs": 2, "exact_max_vertices": 12,
            "adaptive_rounds": 1, "workers": 1, "mutation_values": [1], "memory_file": "mem.jsonl",
            "initial_candidates": [
                {"algorithm": "greedy", "params": {"randomized": False}},
                {"algorithm": "random_search", "params": {"trials": 30}},
                {"algorithm": "local_search", "params": {"restarts": 3, "strategy": "first"}},
                {"algorithm": "simulated_annealing", "params": {"steps": 150}},
                {"algorithm": "tabu_search", "params": {"steps": 100, "tenure": 4}},
                {"algorithm": "genetic_algorithm", "params": {"pop_size": 12, "generations": 15}},
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            res = run_head_to_head(cfg, tmp)
            self.assertEqual(len(res), 6)
            self.assertEqual([r["rank"] for r in res], [1, 2, 3, 4, 5, 6])
            for fn in ("head_to_head.csv", "head_to_head.json", "head_to_head.svg", "head_to_head_report.html"):
                self.assertTrue((Path(tmp) / fn).exists(), f"Missing {fn}")

if __name__ == "__main__":
    unittest.main()
