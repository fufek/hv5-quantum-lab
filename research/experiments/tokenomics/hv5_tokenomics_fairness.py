#!/usr/bin/env python3
"""Fairness, cash-resilience and creator double-compensation sensitivity study."""
from __future__ import annotations
import argparse, csv, json
from pathlib import Path
from hv5_tokenomics_stress import PROFILES, ACTIVITY, economics

EMPLOYEE_COUNTS = (10, 25, 50)
COMMUNITY_COUNTS = (100, 500, 2000)
CONTRIBUTION_WEIGHTS = (0.25, 0.5, 1.0)
INITIAL_CASH_MONTHS = (3, 6)
RESERVE_TARGET_MONTHS = 6
CREATOR_RATES = (0.0, 2.5, 5.0)
CREATOR_CAPS = (None, 2500.0, 5000.0)
TOKEN_VALUES = (0.001, 0.01, 0.1)
PAYOUT_POLICIES = ("before_reserve", "after_reserve_floor")
SUPPLY = 100_000_000


def simulate(path, profile, activity, employees, community, community_weight,
             initial_cash_months, creator_rate, creator_cap, token_value, payout_policy):
    alloc = PROFILES[profile]
    employee_tokens = SUPPLY * alloc["employees"] / 100
    community_tokens = SUPPLY * alloc["community"] / 100
    creator_tokens = SUPPLY * alloc["creator"] / 100
    activity_multiplier = ACTIVITY[activity]
    community_release = min(1.0, activity_multiplier * 60 / 60)
    community_issued = community_tokens * community_release
    employee_per_person = employee_tokens / employees
    community_per_person = community_issued / community
    # Contribution-normalized ratio is an assumption-driven diagnostic, not a moral fairness score.
    normalized_community = community_per_person / community_weight
    normalized_employee = employee_per_person
    fairness_ratio = normalized_community / normalized_employee if normalized_employee else 0.0

    series = economics(path)
    cash = initial_cash_months * series[0][1]
    initial_cash = cash
    creator_cash = 0.0
    creator_accrued = 0.0
    creator_monthly = []
    reserve_shortfall_months = 0
    insolvent_months = 0
    minimum_cash = cash
    total_positive_profit = 0.0
    total_losses = 0.0
    for month, (revenue, costs) in enumerate(series, 1):
        net = revenue - costs
        total_positive_profit += max(0.0, net)
        total_losses += max(0.0, -net)
        cash_before_share = cash + net
        proposed = max(0.0, net) * creator_rate / 100
        if creator_cap is not None:
            proposed = min(proposed, max(0.0, creator_cap - creator_accrued))
        creator_accrued += proposed
        if payout_policy == "after_reserve_floor":
            target = RESERVE_TARGET_MONTHS * costs
            paid = min(proposed, max(0.0, cash_before_share - target))
        else:
            # Do not model a cash payment larger than available cash. Any unpaid
            # earned amount remains an accrued liability, not a cash outflow.
            paid = min(proposed, max(0.0, cash_before_share))
        creator_cash += paid
        cash = cash_before_share - paid
        target = RESERVE_TARGET_MONTHS * costs
        if cash < target:
            reserve_shortfall_months += 1
        if cash < 0:
            insolvent_months += 1
        minimum_cash = min(minimum_cash, cash)
        creator_monthly.append(paid)

    creator_token_notional = creator_tokens * token_value
    creator_total_notional = creator_token_notional + creator_cash
    employee_notional = employee_per_person * token_value
    community_notional = community_per_person * token_value
    return {
        "economic_path": path, "allocation_profile": profile, "activity": activity,
        "employees": employees, "community_active_members": community,
        "assumed_community_contribution_weight": community_weight,
        "community_per_person_tokens": round(community_per_person, 6),
        "employee_per_person_tokens": round(employee_per_person, 6),
        "community_to_employee_per_person_ratio": round(community_per_person / employee_per_person, 6),
        "contribution_normalized_community_to_employee_ratio": round(fairness_ratio, 6),
        "community_release_fraction": community_release,
        "token_reserve_percent": alloc["reserve"],
        "token_reserve_units": SUPPLY * alloc["reserve"] / 100,
        "initial_cash_reserve_months": initial_cash_months,
        "initial_cash_reserve": round(initial_cash, 6),
        "cash_reserve_target_months": RESERVE_TARGET_MONTHS,
        "minimum_cash_reserve": round(minimum_cash, 6),
        "cash_reserve_shortfall_months": reserve_shortfall_months,
        "cash_insolvency_months": insolvent_months,
        "total_operating_losses": round(total_losses, 6),
        "total_positive_operating_profit": round(total_positive_profit, 6),
        "creator_payout_policy": payout_policy,
        "creator_profit_share_percent": creator_rate,
        "creator_profit_share_cap": creator_cap,
        "creator_profit_share_accrued": round(creator_accrued, 6),
        "creator_profit_share_paid": round(creator_cash, 6),
        "creator_profit_share_unpaid": round(max(0.0, creator_accrued - creator_cash), 6),
        "creator_token_allocation": round(creator_tokens, 6),
        "assumed_token_value": token_value,
        "creator_token_notional_value": round(creator_token_notional, 6),
        "creator_combined_notional_value_accrued": round(creator_token_notional + creator_accrued, 6),
        "creator_combined_notional_value_paid": round(creator_token_notional + creator_cash, 6),
        "creator_to_employee_per_person_value_ratio_accrued": round((creator_token_notional + creator_accrued) / employee_notional, 6) if employee_notional else None,
        "creator_to_community_per_person_value_ratio_accrued": round((creator_token_notional + creator_accrued) / community_notional, 6) if community_notional else None,
    }


def matrix():
    cases = []
    for path in ("steady_growth", "downturn_recovery", "loss_then_recovery", "volatile"):
      for profile in PROFILES:
       for activity in ACTIVITY:
        for emp, comm, weight in zip(EMPLOYEE_COUNTS, COMMUNITY_COUNTS, CONTRIBUTION_WEIGHTS):
         for initial in INITIAL_CASH_MONTHS:
          for rate in CREATOR_RATES:
           for cap in CREATOR_CAPS:
            for value in TOKEN_VALUES:
             for policy in PAYOUT_POLICIES:
              cases.append(simulate(path, profile, activity, emp, comm, weight,
                                    initial, rate, cap, value, policy))
    return cases


def write_outputs(cases, out):
    out.mkdir(parents=True, exist_ok=True)
    (out/"tokenomics_fairness_v04.json").write_text(json.dumps(cases, indent=2)+"\n", encoding="utf-8")
    fields=list(cases[0])
    with (out/"tokenomics_fairness_v04.csv").open("w", newline="", encoding="utf-8") as f:
        w=csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(cases)
    lines=["# HV5 Tokenomics Fairness & Resilience v0.4","",
      "**Research-only. No real assets or compensation are created.**","",
      f"- Total cases: {len(cases):,}.",
      "- Employee/community per-person awards are shown separately from contribution-normalized comparisons.",
      "- Cash operating reserve is modeled separately from the token reserve pool.",
      "- Creator combined-value comparisons use explicit hypothetical token values; these are sensitivity assumptions, not market prices.","",
      "## Important distinction","",
      "The v0.3 reserve was a reserved token allocation, not cash available to pay operating costs. This experiment separately models a cash buffer initialized at 3 or 6 months of initial operating costs, with a 6-month target. A token reserve cannot fund payroll or losses unless it is sold or otherwise made liquid; this experiment assumes no such liquidity.","",
      "## Interpretation limits","",
      "- Contribution weights and headcounts are hypothetical. They cannot establish fairness without actual roles, hours, outcomes, and eligibility rules.",
      "- Token values are illustrative only; there is no market, liquidity, tax, legal, vesting-transfer or dilution model.",
      "- Creator token allocation and profit-share are shown separately and as a combined notional only under each assumed token value.",
      "- The reserve stress test excludes financing, taxes, capital expenditure, working-capital timing and unexpected liabilities."]
    (out/"tokenomics_fairness_v04.md").write_text("\n".join(lines)+"\n", encoding="utf-8")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out-dir", type=Path, default=Path("tokenomics-v04-results"))
    a=p.parse_args(); cases=matrix(); write_outputs(cases,a.out_dir)
    print(json.dumps({"cases":len(cases),"cash_insolvency_cases":sum(c["cash_insolvency_months"]>0 for c in cases),
      "reserve_shortfall_cases":sum(c["cash_reserve_shortfall_months"]>0 for c in cases),
      "creator_cap_violations":sum(c["creator_profit_share_cap"] is not None and c["creator_profit_share_paid"]>c["creator_profit_share_cap"]+1e-8 for c in cases)},indent=2))


if __name__=="__main__": main()
