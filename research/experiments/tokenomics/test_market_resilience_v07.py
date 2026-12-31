import unittest
from market_resilience_v07 import simulate, sell_waves

class StressTests(unittest.TestCase):
    def test_zero_bids(self):
        r = simulate([100, 200], 0, 0)
        self.assertEqual((r.sold, r.unsold, r.proceeds, r.last_price), (0, 300, 0, None))
    def test_initial_bids_exhausted(self):
        r = simulate([100, 200], 50, 0)
        self.assertEqual((r.sold, r.unsold), (50, 250))
    def test_demand_increases_fill(self):
        a = simulate([100, 100], 0, 10)
        b = simulate([100, 100], 0, 100)
        self.assertGreater(b.sold, a.sold)
    def test_whale_conservation(self):
        self.assertAlmostEqual(sum(sell_waves(1000, 10, .8, 4, .5)), 600)
    def test_price_falls(self):
        r = simulate([100, 100], 1000, 0)
        self.assertLess(r.last_price, 1)
        self.assertLess(r.proceeds, 200)

if __name__ == "__main__":
    unittest.main()
