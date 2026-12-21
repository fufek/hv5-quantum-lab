import tempfile
import unittest
from pathlib import Path
from hv5.graph import random_graph, barabasi_albert_graph, bipartite_graph, load_gset_graph
from hv5.algorithms import memetic_algorithm, tabu_search, exact_optimum
from hv5.head2head import run_head_to_head, wilcoxon_signed_rank_test

class TestV08Features(unittest.TestCase):
    def test_generators_and_gset(self):
        ba = barabasi_albert_graph(12, 2, 1, 5, seed=1)
        self.assertEqual(ba.n, 12)
        bip = bipartite_graph(10, 1.0, 2, 2, seed=1)
        opt, _ = exact_optimum(bip, "max_cut")
        self.assertEqual(opt, sum(w for _, _, w in bip.edges))

        with tempfile.TemporaryDirectory() as tmp:
            gfile = Path(tmp) / "sample.gset"
            gfile.write_text("4 3\n1 2 5\n2 3 7\n3 4 2\n", encoding="utf-8")
            g = load_gset_graph(gfile)
            self.assertEqual(g.n, 4)
            self.assertEqual(len(g.edges), 3)

    def test_mis_and_memetic(self):
        g = random_graph(10, 0.4, 1, 1, seed=42)
        opt_mis, _ = exact_optimum(g, "mis")
        asg = memetic_algorithm(g, pop_size=10, generations=10, problem="mis", seed=1)
        self.assertLessEqual(g.mis_value(asg), opt_mis)
        self.assertGreater(g.mis_value(asg), 0)

    def test_wilcoxon(self):
        _, p = wilcoxon_signed_rank_test([10, 12, 11, 13, 14, 15], [5, 6, 4, 7, 8, 6])
        self.assertLess(p, 0.05)

if __name__ == "__main__":
    unittest.main()
