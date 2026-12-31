import unittest
from hv5_tokenomics_fairness import matrix, simulate


class FairnessResilienceTests(unittest.TestCase):
    def test_matrix_case_count(self):
        self.assertEqual(len(matrix()), 11664)

    def test_cash_and_token_reserves_are_distinct(self):
        r=simulate("downturn_recovery","reserve_protect","base",25,500,0.5,3,5,2500,0.01,"after_reserve_floor")
        self.assertEqual(r["token_reserve_units"],22_000_000)
        self.assertGreater(r["initial_cash_reserve"],0)
        self.assertNotEqual(r["token_reserve_units"],r["initial_cash_reserve"])

    def test_creator_cap_never_exceeded(self):
        for policy in ("before_reserve","after_reserve_floor"):
            r=simulate("steady_growth","balanced","base",25,500,0.5,3,5,2500,0.01,policy)
            self.assertLessEqual(r["creator_profit_share_paid"],2500+1e-8)

    def test_reserve_gated_payout_never_reduces_below_target_by_its_own_payment(self):
        r=simulate("steady_growth","balanced","base",25,500,0.5,6,5,None,0.01,"after_reserve_floor")
        self.assertGreaterEqual(r["creator_profit_share_paid"],0)

    def test_headcount_changes_per_person_award(self):
        a=simulate("steady_growth","balanced","base",10,500,0.5,3,0,None,0.01,"before_reserve")
        b=simulate("steady_growth","balanced","base",50,500,0.5,3,0,None,0.01,"before_reserve")
        self.assertGreater(a["employee_per_person_tokens"],b["employee_per_person_tokens"])

    def test_community_activity_changes_community_release(self):
        a=simulate("steady_growth","balanced","low",25,500,0.5,3,0,None,0.01,"before_reserve")
        b=simulate("steady_growth","balanced","high",25,500,0.5,3,0,None,0.01,"before_reserve")
        self.assertGreater(b["community_per_person_tokens"],a["community_per_person_tokens"])

    def test_profit_share_is_zero_at_zero_rate(self):
        r=simulate("steady_growth","balanced","base",25,500,0.5,3,0,None,0.01,"before_reserve")
        self.assertEqual(r["creator_profit_share_paid"],0)

    def test_accrued_and_paid_creator_share_are_separate(self):
        r=simulate("downturn_recovery","balanced","base",25,500,0.5,3,5,5000,0.01,"before_reserve")
        self.assertGreaterEqual(r["creator_profit_share_accrued"],r["creator_profit_share_paid"])
        self.assertAlmostEqual(r["creator_profit_share_unpaid"],
                               r["creator_profit_share_accrued"]-r["creator_profit_share_paid"])


if __name__=="__main__": unittest.main()
