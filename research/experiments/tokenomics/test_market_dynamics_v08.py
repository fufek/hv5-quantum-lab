import unittest
from market_dynamics_v08 import simulate, make_waves

class DynamicsTests(unittest.TestCase):
    def test_zero_demand_never_clears(self):
        r=simulate([100,200],0,1000,periods=8)
        self.assertEqual(r.sold,0)
        self.assertEqual(r.backlog,300)
        self.assertIsNone(r.periods_to_clear)
    def test_backlog_retries_and_clears(self):
        r=simulate([100,200],100,10000,elasticity=0,periods=8,impact=0)
        self.assertEqual(r.sold,300)
        self.assertEqual(r.backlog,0)
        self.assertIsNotNone(r.periods_to_clear)
    def test_more_demand_reduces_backlog(self):
        a=simulate([1000]*5,50,1000,periods=10)
        b=simulate([1000]*5,200,1000,periods=10)
        self.assertLess(b.backlog,a.backlog)
    def test_price_elastic_demand_rises_after_price_drop(self):
        r=simulate([5000,0],100,100,elasticity=2,periods=2)
        self.assertGreater(r.sold,100)
    def test_wave_conservation(self):
        self.assertAlmostEqual(sum(make_waves(1000,10,.8,.5)),600)
    def test_invalid_depth(self):
        with self.assertRaises(ValueError):
            simulate([1],1,0)

if __name__ == "__main__":
    unittest.main()
