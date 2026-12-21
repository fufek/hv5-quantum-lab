import tempfile
import unittest
from pathlib import Path
from hv5.anytime import run_gset_anytime_study

class TestAnytimeConvergence(unittest.TestCase):
    def test_anytime_curve_generation(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp) / "cache"
            cache.mkdir()
            (cache / "G1.gset").write_text("6 7\n1 2 1\n2 3 1\n3 4 1\n4 5 1\n5 6 1\n6 1 1\n1 4 1\n", encoding="utf-8")
            profiles = [
                {"algorithm": "tabu_search", "params": {"steps": 40, "tenure": 3}},
                {"algorithm": "simulated_annealing", "params": {"steps": 200}},
            ]
            out_dir = Path(tmp) / "out"
            traces = run_gset_anytime_study("G1", profiles, str(out_dir), seed=7, cache_dir=str(cache))
            self.assertEqual(len(traces), 2)
            self.assertEqual(traces[0]["best_score"], 7)
            self.assertTrue((out_dir / "anytime_report.html").exists())
            self.assertTrue((out_dir / "anytime_traces.json").exists())

if __name__ == "__main__":
    unittest.main()
