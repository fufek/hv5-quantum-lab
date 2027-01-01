import unittest
from market_stochastic_v09 import simulate, repeated_waves

class StochasticTests(unittest.TestCase):
    def test_seed_reproducibility(self):
        args=([1000]*8,200,1000)
        self.assertEqual(simulate(*args,seed=42),simulate(*args,seed=42))
    def test_zero_capital_and_budget(self):
        r=simulate([100,200],1000,1000,buyer_cash=0,monthly_budget=0,periods=5)
        self.assertEqual(r.sold,0)
        self.assertEqual(r.backlog,300)
        self.assertEqual(r.proceeds,0)
    def test_capital_limits_sales(self):
        r=simulate([10000],10000,1000,buyer_cash=100,monthly_budget=0,volatility=0,periods=1)
        self.assertLessEqual(r.sold,100)
    def test_delayed_response(self):
        a=simulate([1000]*3,100,1000,response_lag=0,seed=9,volatility=0,periods=3)
        b=simulate([1000]*3,100,1000,response_lag=2,seed=9,volatility=0,periods=3)
        self.assertLess(b.sold,a.sold)
    def test_repeated_shocks(self):
        waves=repeated_waves(1000,12,.8,.5,3)
        self.assertEqual(len(waves),12)
        self.assertGreater(waves[2],waves[0])
    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            simulate([-1],10,100)

if __name__ == "__main__":
    unittest.main()
