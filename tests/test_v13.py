import unittest
from hv5.graph import random_graph
from hv5.algorithms import iterated_local_search, exact_optimum

class TestV13AccelerationAndILS(unittest.TestCase):
    def test_ils_all_problems(self):
        g = random_graph(10, 0.45, 1, 8, seed=77)
        for prob in ('max_cut', 'mis', 'coloring'):
            opt, _ = exact_optimum(g, prob)
            asg = iterated_local_search(g, iterations=15, problem=prob, seed=77)
            self.assertLessEqual(g.evaluate_objective(asg, prob), opt)

if __name__ == '__main__':
    unittest.main()
