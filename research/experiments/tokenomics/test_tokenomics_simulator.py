import unittest
from hv5_tokenomics_simulator import simulate


class TokenomicsSimulatorTests(unittest.TestCase):
    def test_default_allocations_sum_to_max_supply_after_full_vesting(self):
        result = simulate(max_supply=1_000_000, months=60)
        self.assertAlmostEqual(result["issued_total"], 1_000_000)
        self.assertAlmostEqual(result["remaining_unissued"], 0)

    def test_creator_accrues_gradually(self):
        early = simulate(max_supply=1_000_000, months=1)
        later = simulate(max_supply=1_000_000, months=12)
        self.assertGreater(later["creator_tokens_accrued"], early["creator_tokens_accrued"])
        self.assertLess(early["creator_tokens_accrued"], 50_000)

    def test_community_scenario_changes_only_community_pool_release(self):
        low = simulate(max_supply=1_000_000, months=12, scenario="low")
        high = simulate(max_supply=1_000_000, months=12, scenario="high")
        self.assertGreater(high["released_by_role"]["community"], low["released_by_role"]["community"])
        self.assertAlmostEqual(high["released_by_role"]["creator"], low["released_by_role"]["creator"])
        self.assertAlmostEqual(high["released_by_role"]["employees"], low["released_by_role"]["employees"])

    def test_invalid_allocation_rejected(self):
        with self.assertRaises(ValueError):
            simulate(allocations={"employees": 100})


if __name__ == "__main__":
    unittest.main()
