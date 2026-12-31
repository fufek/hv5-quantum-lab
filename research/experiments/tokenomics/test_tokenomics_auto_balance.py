import unittest
from hv5_tokenomics_auto_balance import matrix, optimize_case, choose_rates

class AutoBalanceTests(unittest.TestCase):
    def test_shareholder_and_executive_fixed_rates(self):
        for path in ("steady_growth", "downturn_recovery", "loss_then_recovery", "volatile"):
            rates, _ = choose_rates(path, 25, 500, 0.5, 3)
            self.assertEqual(rates["shareholders"], 3.0)
            self.assertEqual(rates["executive"], 7.0)

    def test_matrix_size(self):
        self.assertEqual(len(matrix()), 216)

    def test_every_rate_set_sums_to_100(self):
        for row in matrix():
            self.assertAlmostEqual(row["rate_sum_percent"], 100.0, places=5)

    def test_rates_are_nonnegative(self):
        for row in matrix():
            for key in ("employees_rate_percent","community_rate_percent","shareholders_rate_percent",
                        "executive_rate_percent","creator_rate_percent","reserve_rate_percent"):
                self.assertGreaterEqual(row[key], 0)

    def test_contribution_normalized_per_capita_is_equalized(self):
        for row in matrix():
            self.assertAlmostEqual(row["contribution_normalized_community_employee_ratio"], 1.0, places=5)

    def test_creator_disabled_under_deep_downturn(self):
        rates, diag = choose_rates("downturn_recovery",25,500,0.5,3)
        self.assertEqual(rates["creator"], 0.0)

    def test_reserve_rises_with_stress(self):
        low, _ = choose_rates("steady_growth",25,500,0.5,6)
        high, _ = choose_rates("downturn_recovery",25,500,0.5,3)
        self.assertGreaterEqual(high["reserve"], low["reserve"])

    def test_reserve_and_creator_bounds(self):
        for row in matrix():
            self.assertGreaterEqual(row["reserve_rate_percent"],12)
            self.assertLessEqual(row["reserve_rate_percent"],30)
            self.assertIn(row["creator_rate_percent"],(0,2.5,5))

if __name__=="__main__": unittest.main()
