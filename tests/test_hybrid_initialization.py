import unittest

from hv5.algorithms import tabu_search, variable_neighborhood_search
from hv5.graph import Graph


class HybridInitializationTests(unittest.TestCase):
    def setUp(self):
        self.graph = Graph(4, ((0, 1, 3), (1, 2, 2), (2, 3, 4), (0, 3, 1), (0, 2, 2)))
        self.algorithms = (tabu_search, variable_neighborhood_search)

    def test_initial_assignment_is_accepted_and_observed(self):
        initial = [0, 0, 1, 1]
        for algorithm in self.algorithms:
            with self.subTest(algorithm=algorithm.__name__):
                events = []
                result = algorithm(
                    self.graph,
                    initial_assignment=initial,
                    progress_callback=events.append,
                    seed=17,
                )
                self.assertEqual(len(result), self.graph.n)
                self.assertTrue(set(result) <= {0, 1})
                self.assertGreaterEqual(self.graph.cut_value(result), self.graph.cut_value(initial))
                self.assertTrue(events)
                self.assertEqual(events[0]["step"], 0)
                self.assertEqual(events[0]["best_score"], self.graph.cut_value(initial))
                self.assertTrue(all(event["elapsed_ms"] >= 0 for event in events))
                self.assertTrue(all({"step", "elapsed_ms", "best_score"} <= event.keys() for event in events))

    def test_invalid_initial_assignments_are_rejected(self):
        invalid = (([0, 1], "length"), ([0, 1, 0, 2], "0/1"), ([0, 1, 0, True], "0/1"))
        for algorithm in self.algorithms:
            for initial, message in invalid:
                with self.subTest(algorithm=algorithm.__name__, initial=initial):
                    with self.assertRaisesRegex(ValueError, message):
                        algorithm(self.graph, initial_assignment=initial)

    def test_initial_assignment_is_max_cut_only(self):
        for algorithm in self.algorithms:
            with self.subTest(algorithm=algorithm.__name__):
                with self.assertRaisesRegex(ValueError, "only for max_cut"):
                    algorithm(self.graph, problem="mis", initial_assignment=[0, 1, 0, 1])

    def test_legacy_seeded_calls_remain_deterministic(self):
        self.assertEqual(
            tabu_search(self.graph, steps=20, seed=9),
            tabu_search(self.graph, steps=20, seed=9),
        )
        self.assertEqual(
            variable_neighborhood_search(self.graph, iterations=3, seed=9),
            variable_neighborhood_search(self.graph, iterations=3, seed=9),
        )


if __name__ == "__main__":
    unittest.main()
