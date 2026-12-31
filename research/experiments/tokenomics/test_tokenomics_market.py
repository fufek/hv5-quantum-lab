import unittest
from hv5_tokenomics_market import PRICES, QUOTE_LIQUIDITY, SELL_FRACTIONS, amm_sell, run_matrix, simulate_case
from hv5_tokenomics_auto_balance import matrix

class MarketModelTests(unittest.TestCase):
    def test_scenario_matrix_dimensions(self):
        self.assertEqual(len(matrix()), 216)
        self.assertEqual(len(PRICES), 3)
        self.assertEqual(len(QUOTE_LIQUIDITY), 3)
        self.assertEqual(len(SELL_FRACTIONS), 3)

    def test_vesting_completes_at_horizon(self):
        case = matrix()[0]
        rows = simulate_case(case, 0.01, 100000, 0.5)
        for row in rows:
            self.assertAlmostEqual(row["unlocked_tokens_60m"], row["allocated_tokens"], places=5)

    def test_reserve_not_allocated_to_groups(self):
        case = matrix()[0]
        rows = simulate_case(case, 0.01, 100000, 0.5)
        self.assertNotIn("reserve", {r["group"] for r in rows})

    def test_amm_proceeds_nonnegative_and_price_does_not_rise_on_sell(self):
        proceeds, token_reserve, quote_reserve = amm_sell(10_000_000, 100_000, 1_000_000)
        self.assertGreaterEqual(proceeds, 0)
        self.assertGreater(token_reserve, 10_000_000)
        self.assertLess(quote_reserve / token_reserve, 0.01)

    def test_zero_sell_has_zero_proceeds(self):
        proceeds, x, y = amm_sell(1000, 100, 0)
        self.assertEqual(proceeds, 0)
        self.assertEqual(x, 1000)
        self.assertEqual(y, 100)

    def test_complete_matrix_values_are_nonnegative(self):
        rows = run_matrix()
        self.assertTrue(all(r["simulated_sale_proceeds_pln"] >= 0 for r in rows))
        self.assertTrue(all(r["remaining_unlocked_tokens"] >= -1e-6 for r in rows))

if __name__ == "__main__":
    unittest.main()
