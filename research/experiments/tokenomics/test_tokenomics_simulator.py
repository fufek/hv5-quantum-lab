import math
import unittest

from hv5_tokenomics_simulator import simulate


class TokenomicsSimulatorTests(unittest.TestCase):
    def test_default_allocations_sum_to_max_supply_after_full_vesting(self):
        result = simulate(max_supply=1_000_000, months=60)
        self.assertAlmostEqual(result["issued_total"], 1_000_000)
        self.assertAlmostEqual(result["remaining_unissued"], 0)

    def test_creator_token_allocation_accrues_gradually(self):
        early = simulate(max_supply=1_000_000, months=1)
        later = simulate(max_supply=1_000_000, months=12)
        self.assertGreater(later["creator_tokens_accrued"], early["creator_tokens_accrued"])
        self.assertLess(early["creator_tokens_accrued"], 50_000)

    def test_profit_share_is_separate_from_creator_token_allocation(self):
        result = simulate(
            max_supply=1_000_000,
            months=12,
            monthly_revenue=10_000,
            monthly_operating_costs=8_000,
            creator_profit_share_percent=5,
        )
        self.assertAlmostEqual(result["creator_tokens_accrued"], 10_000)
        self.assertAlmostEqual(result["creator_profit_share_accrued"], 1_200)
        self.assertEqual(result["creator_token_allocation_percent"], 5)

    def test_profit_share_uses_positive_net_profit_only(self):
        result = simulate(
            months=3,
            monthly_revenue=5_000,
            monthly_operating_costs=6_000,
            creator_profit_share_percent=20,
        )
        self.assertEqual(result["creator_profit_share_accrued"], 0)

    def test_profit_share_cap_is_respected(self):
        result = simulate(
            months=12,
            monthly_revenue=10_000,
            monthly_operating_costs=0,
            creator_profit_share_percent=10,
            creator_profit_share_cap=2_500,
        )
        self.assertAlmostEqual(result["creator_profit_share_accrued"], 2_500)

    def test_activity_scenario_changes_only_community_release(self):
        low = simulate(max_supply=1_000_000, months=12, scenario="low")
        high = simulate(max_supply=1_000_000, months=12, scenario="high")
        self.assertGreater(high["released_by_role"]["community"], low["released_by_role"]["community"])
        self.assertAlmostEqual(high["released_by_role"]["creator"], low["released_by_role"]["creator"])
        self.assertAlmostEqual(high["released_by_role"]["employees"], low["released_by_role"]["employees"])

    def test_high_activity_accelerates_but_does_not_exceed_community_pool(self):
        result = simulate(max_supply=1_000_000, months=60, scenario="high")
        self.assertAlmostEqual(result["released_by_role"]["community"], 400_000)
        self.assertLessEqual(result["issued_total"], result["max_supply"])

    def test_low_activity_leaves_exact_unissued_community_balance(self):
        result = simulate(max_supply=1_000_000, months=60, scenario="low")
        self.assertEqual(result["issued_total"], 800_000)
        self.assertEqual(result["remaining_unissued"], 200_000)
        self.assertEqual(result["released_by_role"]["community"], 200_000)

    def test_invalid_allocation_rejected(self):
        with self.assertRaises(ValueError):
            simulate(allocations={"employees": 100})

    def test_non_finite_and_invalid_parameters_rejected(self):
        with self.assertRaises(ValueError):
            simulate(max_supply=math.nan)
        with self.assertRaises(ValueError):
            simulate(months=2.5)
        with self.assertRaises(ValueError):
            simulate(creator_profit_share_percent=101)
        with self.assertRaises(ValueError):
            simulate(vesting_months={**{
                "employees": 48, "shareholders": 60, "community": 60,
                "executive": 60, "creator": 60, "reserve": 60,
            }, "creator": 2.5})


if __name__ == "__main__":
    unittest.main()
