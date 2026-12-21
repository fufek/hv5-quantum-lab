import json
import tempfile
import unittest
from pathlib import Path
from hv5.graph import random_graph
from hv5.algorithms import ant_colony_optimization, exact_optimum
from hv5.graph_viz import render_solution_graph_svg
from hv5.paper import export_latex_paper

class TestV15AcoMisVizAndLatex(unittest.TestCase):
    def test_aco_all_problems(self):
        g = random_graph(10, 0.45, 1, 8, seed=88)
        for prob in ("max_cut", "mis", "coloring"):
            opt, _ = exact_optimum(g, prob)
            asg = ant_colony_optimization(g, ants=8, iterations=10, problem=prob, seed=88)
            self.assertLessEqual(g.evaluate_objective(asg, prob), opt)

    def test_mis_graph_svg_rendering(self):
        g = random_graph(8, 0.4, 1, 5, seed=12)
        asg = ant_colony_optimization(g, ants=6, iterations=8, problem="mis", seed=12)
        svg = render_solution_graph_svg(g, asg, problem="mis", title="MIS Petersen Test")
        self.assertIn("<svg", svg)
        self.assertIn("MIS Petersen Test", svg)

    def test_latex_paper_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            fake_ckpt = {
                "version": "1.5.0",
                "completed_stages": {
                    "adaptive": {
                        "selected_candidate": {"algorithm": "ant_colony_optimization", "params": {"ants": 16}},
                        "training_mean_score": 120.5,
                        "test_mean_score": 119.0,
                        "adaptive_candidates_evaluated": 5,
                    },
                    "h2h": {
                        "ranking": [
                            {"rank": 1, "algorithm": "ant_colony_optimization", "mean_score": 119.0, "std_score": 4.2, "wins": 10, "total_graphs": 10, "p_vs_leader": 1.0, "time_ms": 25.0}
                        ]
                    },
                    "gset": {
                        "rows": [
                            {"instance": "G11", "vertices": 800, "edges": 1600, "best_algorithm": "tabu_search", "hv5_score": 546, "best_known_value": 564, "ratio_to_bkv": 0.9681, "time_s": 2.1}
                        ]
                    }
                }
            }
            (tdir / "checkpoint_state.json").write_text(json.dumps(fake_ckpt), encoding="utf-8")
            tex_file = export_latex_paper(str(tdir))
            self.assertTrue(tex_file.exists())
            content = tex_file.read_text(encoding="utf-8")
            self.assertIn("\\documentclass", content)
            self.assertIn(r"ant\_colony\_optimization", content)

if __name__ == "__main__":
    unittest.main()
