import tempfile, unittest
from pathlib import Path
from hv5.graph import bipartite_graph, load_any_graph
from hv5.graph_viz import render_solution_html
from hv5.meta_export import analyze_graph_profile, export_qubo_and_lp, auto_select_solve

class TestV30MetaAndExports(unittest.TestCase):
    def test_profile_and_qubo_lp(self):
        bg = bipartite_graph(8, 0.5, 1, 5, seed=7)
        prof = analyze_graph_profile(bg)
        self.assertTrue(prof["is_bipartite"])
        self.assertEqual(prof["topology_class"], "bipartite")
        with tempfile.TemporaryDirectory() as tmp:
            ex = export_qubo_and_lp(bg, tmp, problem="max_cut")
            self.assertTrue(Path(ex["qubo"]).exists())
            self.assertTrue(Path(ex["lp"]).exists())
            self.assertIn("p qubo", Path(ex["qubo"]).read_text())
            self.assertIn("Maximize", Path(ex["lp"]).read_text())

    def test_auto_select_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = auto_select_solve("data/petersen.graphml", tmp, problem="max_cut", verify_exact=True)
            self.assertEqual(res["exact_optimum"], 12)
            g = load_any_graph("data/petersen.graphml")
            html = render_solution_html(g, [0,1,0,1,0,1,0,1,0,1], "max_cut", "Petersen")
            self.assertIn("hv5-inspector", html)

if __name__ == "__main__":
    unittest.main()
