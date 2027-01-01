import unittest
from market_conservation_v10 import simulate, repeated_waves, _curve_cost

class ConservationTests(unittest.TestCase):
    def test_seed_reproducibility(self):
        args = ([500.0] * 8, 200, 1000)
        self.assertEqual(simulate(*args, seed=42), simulate(*args, seed=42))

    def test_cash_conservation(self):
        r = simulate([1000.0] * 12, 500, 5000, buyer_cash=10000,
                     monthly_budget=1000, volatility=0, periods=20)
        self.assertAlmostEqual(r.buyer_spend, r.proceeds, places=8)

    def test_cash_never_negative_before_replenishment(self):
        r = simulate([10000.0], 10000, 1000, buyer_cash=100, monthly_budget=0,
                     volatility=0, periods=1)
        self.assertGreaterEqual(r.buyer_cash, -1e-8)
        self.assertLessEqual(r.buyer_spend, 100 + 1e-8)

    def test_zero_capital(self):
        r = simulate([100, 200], 1000, 1000, buyer_cash=0,
                     monthly_budget=0, periods=5)
        self.assertEqual(r.sold, 0)
        self.assertAlmostEqual(r.backlog, 300)
        self.assertEqual(r.proceeds, 0)

    def test_delayed_response(self):
        a = simulate([1000] * 4, 100, 1000, response_lag=0,
                     volatility=0, periods=4)
        b = simulate([1000] * 4, 100, 1000, response_lag=2,
                     volatility=0, periods=4)
        self.assertLess(b.sold, a.sold)

    def test_zero_demand(self):
        r = simulate([100, 200], 0, 1000, periods=4)
        self.assertEqual(r.sold, 0)
        self.assertEqual(r.backlog, 300)

    def test_total_supply_accounting(self):
        waves = repeated_waves(1000, 12, .8, .5, 3)
        self.assertEqual(len(waves), 12)
        self.assertAlmostEqual(sum(waves), 1000 * .2 + 4 * 1000 * .8 * .5)
        r = simulate(waves, 0, 1000, periods=12)
        self.assertAlmostEqual(r.total_offered, sum(waves))

    def test_impact_curve_integral(self):
        self.assertAlmostEqual(_curve_cost(0, 10, 1000, 1, .1),
                               10000 * (1 - __import__('math').exp(-.001)))

    def test_zero_impact_linear_cost(self):
        self.assertAlmostEqual(_curve_cost(10, 5, 1000, 2, 0), 10)

    def test_invalid_inputs(self):
        for args in (([-1], 10, 100), ([1], -1, 100), ([1], 10, 0)):
            with self.assertRaises(ValueError):
                simulate(*args)
        with self.assertRaises(ValueError):
            repeated_waves(100, 12, 1.2, .5, 3)
        for kwargs in ({"depth": float("nan")}, {"depth": float("inf")},
                       {"periods": 1.5}, {"response_lag": 0.5}):
            params = {"waves": [1], "base_demand": 1, "depth": 100}
            params.update(kwargs)
            with self.assertRaises(ValueError):
                simulate(**params)

if __name__ == "__main__":
    unittest.main()
