import tempfile
import unittest
from pathlib import Path
from hv5.solver import solve_custom_graph
from hv5.topology import run_topology_matrix
from hv5.graph_viz import render_graph_solution_svg

class TestV10Features(unittest.TestCase):
    def test_petersen_gset_solver_and_svg(self):
        # Graf Petersena: exact Max-Cut = 12, exact MIS = 4, chromatic number = 3 (score = 10 - 3 + 1 = 8)
        with tempfile.TemporaryDirectory() as tmp:
            cfg_mc = {
                "problem": "max_cut", "seed": 1, "exact_max_vertices": 12,
                "initial_candidates": [{"algorithm": "tabu_search", "params": {"steps": 100, "tenure": 4}}]
            }
            res_mc = solve_custom_graph("data/petersen.gset", cfg_mc, tmp, verify_exact=True)
            self.assertEqual(res_mc["best_score"], 12)
            self.assertEqual(res_mc["exact_optimum"], 12)

            cfg_col = {
                "problem": "coloring", "seed": 1, "exact_max_vertices": 12,
                "initial_candidates": [{"algorithm": "tabu_search", "params": {"steps": 100, "tenure": 4}}]
            }
            res_col = solve_custom_graph("data/petersen.gset", cfg_col, tmp, verify_exact=True)
            self.assertEqual(res_col["best_score"], 8)
            self.assertEqual(res_col["domain_summary"]["colors_used"], 3)

            svg_out = Path(tmp) / "petersen.html"
            render_graph_solution_svg("data/petersen.gset", res_col["assignment"], "coloring", str(svg_out))
            self.assertTrue(svg_out.exists())

    def test_topology_matrix(self):
        cfg = {
            "problem": "max_cut", "seed": 5, "vertices": 10, "edge_probability": 0.4,
            "weight_min": 1, "weight_max": 5, "train_graphs": 2, "test_graphs": 4,
            "challenge_graphs": 2, "exact_max_vertices": 12, "adaptive_rounds": 0,
            "workers": 1, "mutation_values": [1], "memory_file": "m.jsonl",
            "initial_candidates": [
                {"algorithm": "greedy", "params": {"randomized": False}},
                {"algorithm": "tabu_search", "params": {"steps": 60, "tenure": 3}}
            ]
        }
        with tempfile.TemporaryDirectory() as tmp:
            rows = run_topology_matrix(cfg, tmp)
            self.assertEqual(len(rows), 6)  # 2 algorytmy x 3 topologie
            self.assertTrue((Path(tmp) / "topology_matrix_report.html").exists())

if __name__ == "__main__":
    unittest.main()
