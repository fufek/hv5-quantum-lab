import tempfile
import unittest
from pathlib import Path
from hv5.graph import random_graph
from hv5.algorithms import variable_neighborhood_search, grasp, exact_optimum
from hv5.suite import run_checkpointed_suite

class TestV14VnsGraspAndSuite(unittest.TestCase):
    def test_vns_and_grasp_all_problems(self):
        g = random_graph(10, 0.45, 1, 8, seed=55)
        for prob in ("max_cut", "mis", "coloring"):
            opt, _ = exact_optimum(g, prob)
            s_vns = g.evaluate_objective(variable_neighborhood_search(g, iterations=10, problem=prob, seed=55), prob)
            s_grasp = g.evaluate_objective(grasp(g, iterations=10, problem=prob, seed=55), prob)
            self.assertLessEqual(s_vns, opt)
            self.assertLessEqual(s_grasp, opt)

    def test_checkpointed_suite_and_resume(self):
        cfg = {
            "adaptive_cfg": {
                "seed": 1, "vertices": 8, "edge_probability": 0.5, "weight_min": 1, "weight_max": 5,
                "train_graphs": 3, "test_graphs": 3, "challenge_graphs": 4, "exact_max_vertices": 10,
                "adaptive_rounds": 1, "workers": 1, "mutation_values": [1, 2], "memory_file": "m.jsonl",
                "initial_candidates": [{"algorithm": "grasp", "params": {"iterations": 4}}]
            },
            "h2h_cfg": {
                "seed": 2, "vertices": 8, "edge_probability": 0.5, "weight_min": 1, "weight_max": 5,
                "test_graphs": 3, "exact_max_vertices": 10, "workers": 1,
                "initial_candidates": [
                    {"algorithm": "grasp", "params": {"iterations": 4}},
                    {"algorithm": "variable_neighborhood_search", "params": {"iterations": 4}}
                ]
            },
            "gset_instances": ["G11"],
            "gset_cfg": {
                "seed": 3,
                "initial_candidates": [{"algorithm": "variable_neighborhood_search", "params": {"iterations": 4}}]
            }
        }
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path("data/gset")
            cache.mkdir(parents=True, exist_ok=True)
            g11 = cache / "G11.gset"
            created_dummy = False
            if not g11.exists():
                g11.write_text("4 4\n1 2 1\n2 3 1\n3 4 1\n4 1 1\n", encoding="utf-8")
                created_dummy = True
            try:
                st1 = run_checkpointed_suite(cfg, tmp, resume=True)
                self.assertTrue((Path(tmp) / "master_report.html").exists())
                self.assertTrue((Path(tmp) / "checkpoint_state.json").exists())
                # Ponowne uruchomienie z resume=True powinno wczytac checkpoint
                st2 = run_checkpointed_suite(cfg, tmp, resume=True)
                self.assertEqual(st1["version"], st2["version"])
            finally:
                if created_dummy and g11.exists():
                    g11.unlink()

if __name__ == "__main__":
    unittest.main()
