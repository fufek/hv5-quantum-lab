import tempfile
import unittest
from pathlib import Path
from hv5.benchmark import run_benchmark

class TestBenchmark(unittest.TestCase):
    def test_multi_scenario_benchmark(self):
        bcfg = {
            "base_config": {
                "seed": 7, "vertices": 8, "edge_probability": 0.5, "weight_min": 1, "weight_max": 5,
                "train_graphs": 3, "test_graphs": 3, "challenge_graphs": 4, "exact_max_vertices": 10,
                "adaptive_rounds": 1, "workers": 1, "mutation_values": [1, 2], "memory_file": "mem.jsonl",
                "initial_candidates": [
                    {"algorithm": "greedy", "params": {"randomized": False}},
                    {"algorithm": "tabu_search", "params": {"steps": 40, "tenure": 3}}
                ]
            },
            "scenarios": [
                {"name": "s_p02", "vertices": 8, "edge_probability": 0.2},
                {"name": "s_p08", "vertices": 12, "edge_probability": 0.8}
            ]
        }
        with tempfile.TemporaryDirectory() as tmp:
            rows = run_benchmark(bcfg, tmp)
            self.assertEqual(len(rows), 2)
            for fn in ("benchmark_summary.csv", "benchmark_summary.json", "benchmark_chart.svg", "benchmark_report.html"):
                self.assertTrue((Path(tmp) / fn).exists(), f"Missing {fn}")
            self.assertTrue((Path(tmp) / "s_p02" / "report.html").exists())

if __name__ == "__main__":
    unittest.main()
