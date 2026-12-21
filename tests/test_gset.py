import tempfile
import unittest
from pathlib import Path
from hv5.gset import run_gset_benchmark, GSET_BEST_KNOWN

class TestGsetIntegration(unittest.TestCase):
    def test_gset_cached_benchmark(self):
        # Test z lokalnym cache (bez wymagania dostepu do sieci w srodowisku testowym)
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp) / "cache"
            cache.mkdir()
            # Symulacja pliku G11 (torus 800 wierzcholkow - tu uproszczony maly graf o nazwie G11)
            (cache / "G11.gset").write_text("4 4\n1 2 1\n2 3 1\n3 4 1\n4 1 1\n", encoding="utf-8")
            cfg = {
                "seed": 1,
                "initial_candidates": [{"algorithm": "tabu_search", "params": {"steps": 30, "tenure": 2}}]
            }
            out_dir = Path(tmp) / "out"
            rows = run_gset_benchmark(["G11"], cfg, str(out_dir), cache_dir=str(cache))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["hv5_score"], 4)
            self.assertEqual(rows[0]["best_known_value"], GSET_BEST_KNOWN["G11"])
            self.assertTrue((out_dir / "gset_report.html").exists())

if __name__ == "__main__":
    unittest.main()
