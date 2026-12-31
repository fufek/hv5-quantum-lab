import unittest

from hv5_tokenomics_stress import PROFILES, run_case, run_matrix


class TokenomicsStressTests(unittest.TestCase):
    def test_matrix_has_expected_case_count(self):
        self.assertEqual(len(run_matrix()), 324)

    def test_allocation_profiles_sum_to_100(self):
        for profile in PROFILES.values():
            self.assertAlmostEqual(sum(profile.values()), 100)

    def test_reserve_is_ring_fenced(self):
        result = run_case("steady_growth", "reserve_protect", "high", 5, 2500)
        self.assertEqual(result["reserve_held_unissued"], 22_000_000)
        self.assertNotIn("reserve", result["released_by_role"])

    def test_creator_share_zero_during_loss_months(self):
        result = run_case("loss_then_recovery", "balanced", "base", 5, None)
        self.assertGreater(result["loss_months"], 0)
        loss_rows = [r for r in result["monthly"] if r["net_profit"] < 0]
        self.assertTrue(all(r["creator_profit_share"] == 0 for r in loss_rows))

    def test_creator_cap_is_never_exceeded(self):
        result = run_case("steady_growth", "balanced", "base", 5, 2500)
        self.assertLessEqual(result["creator_profit_share_accrued"], 2500)
        self.assertAlmostEqual(result["creator_profit_share_accrued"], 2500)

    def test_activity_changes_community_not_other_pools(self):
        low = run_case("steady_growth", "balanced", "low", 0, 0)
        high = run_case("steady_growth", "balanced", "high", 0, 0)
        self.assertGreater(high["released_by_role"]["community"],
                           low["released_by_role"]["community"])
        self.assertEqual(high["released_by_role"]["employees"],
                         low["released_by_role"]["employees"])
        self.assertEqual(high["released_by_role"]["creator"],
                         low["released_by_role"]["creator"])

    def test_no_case_exceeds_supply_or_allocation(self):
        for case in run_matrix():
            self.assertLessEqual(case["issued_to_participants"] +
                                 case["reserve_held_unissued"] +
                                 case["community_unreleased"], 100_000_000.01)


if __name__ == "__main__":
    unittest.main()
