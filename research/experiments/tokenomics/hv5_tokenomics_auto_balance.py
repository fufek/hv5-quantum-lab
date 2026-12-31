#!/usr/bin/env python3
"""Scenario-adaptive token allocation optimizer. Research only; no real assets."""
from __future__ import annotations
import argparse, csv, json
from pathlib import Path
from hv5_tokenomics_stress import economics

SUPPLY = 100_000_000
PATHS = ("steady_growth", "downturn_recovery", "loss_then_recovery", "volatile")
EMPLOYEES = (10, 25, 50)
COMMUNITY = (100, 500, 2000)
COMMUNITY_WEIGHTS = (0.25, 0.5, 1.0)
CASH_BUFFERS = (3, 6)

def choose_rates(path, employees, community, community_weight, cash_buffer_months):
    """Derive all six pool rates from scenario inputs, with explicit guardrails.

    Employee/community split equalizes token units per assumed contribution point.
    Shareholder/executive pools are bounded policy assumptions. Reserve rises with
    modeled cash stress; creator pool falls to zero under reserve stress.
    """
    series = economics(path)
    cash = cash_buffer_months * series[0][1]
    peak_drawdown = 0.0
    running = 0.0
    total_profit = 0.0
    for revenue, costs in series:
        net = revenue - costs
        running += net
        peak_drawdown = max(peak_drawdown, -running)
        cash += net
        total_profit += net
    starting_cash = cash_buffer_months * series[0][1]
    stress = min(1.0, peak_drawdown / max(starting_cash, 1.0))
    reserve = round(min(30.0, 12.0 + 18.0 * stress), 6)
    shareholder = 15.0
    executive = 5.0
    # Profit share is only enabled when the modeled path ends cash-positive and
    # cumulative operating profit is positive; it is capped at 5% of supply.
    creator = 0.0 if cash <= 0 or total_profit <= 0 or stress >= 0.5 else (
        5.0 if stress < 0.15 else 2.5)
    distributable = 100.0 - reserve - shareholder - executive - creator
    emp_weight = employees * 1.0
    community_weighted = community * community_weight
    total_weight = emp_weight + community_weighted
    employee = distributable * emp_weight / total_weight
    community_pct = distributable - employee
    rates = {
        "employees": employee, "community": community_pct,
        "shareholders": shareholder, "executive": executive,
        "creator": creator, "reserve": reserve,
    }
    # Numerical normalization, preserving the community remainder.
    rates["community"] += 100.0 - sum(rates.values())
    return rates, {
        "cash_end": round(cash, 6), "peak_cumulative_operating_drawdown": round(peak_drawdown, 6),
        "cash_stress_index": round(stress, 6), "cumulative_operating_profit": round(total_profit, 6),
        "creator_profit_share_enabled": creator > 0,
    }

def optimize_case(path, employees, community, community_weight, cash_buffer_months):
    rates, diagnostics = choose_rates(path, employees, community, community_weight, cash_buffer_months)
    employee_per_person = SUPPLY * rates["employees"] / 100 / employees
    community_per_person = SUPPLY * rates["community"] / 100 / community
    ratio = (community_per_person / community_weight) / employee_per_person
    return {
        "economic_path": path, "employees": employees, "community_active_members": community,
        "community_contribution_weight_assumption": community_weight,
        "initial_cash_buffer_months": cash_buffer_months,
        **{f"{k}_rate_percent": round(v, 6) for k, v in rates.items()},
        "rate_sum_percent": round(sum(rates.values()), 8),
        "employee_tokens_per_person": round(employee_per_person, 6),
        "community_tokens_per_person": round(community_per_person, 6),
        "contribution_normalized_community_employee_ratio": round(ratio, 6),
        **diagnostics,
    }

def matrix():
    return [optimize_case(p,e,c,w,b) for p in PATHS for e in EMPLOYEES
            for c in COMMUNITY for w in COMMUNITY_WEIGHTS for b in CASH_BUFFERS]

def write_outputs(rows, out):
    out.mkdir(parents=True, exist_ok=True)
    (out/"auto_balance_v05.json").write_text(json.dumps(rows, indent=2)+"\n", encoding="utf-8")
    with (out/"auto_balance_v05.csv").open("w", newline="", encoding="utf-8") as f:
        writer=csv.DictWriter(f, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    lines=["# HV5 Tokenomics Auto-Balance v0.5","",
      "**Research-only. No real token, payment, compensation or financial right is created.**","",
      f"- Scenarios: {len(rows)} (4 economic paths × 3 employee counts × 3 community counts × 3 contribution weights × 2 cash buffers).",
      "- Each scenario derives all six allocation rates automatically; every rate set sums to 100%.",
      "- Employee/community split equalizes per-person tokens per assumed contribution point.",
      "- Shareholder pool is held at 15%, executive at 5% as explicit test assumptions.",
      "- Cash-stress reserve adjusts from 12% to 30%; creator pool is 0%, 2.5% or 5% under modeled eligibility rules.","",
      "## How the automatic adjustment works","",
      "1. Estimate the maximum cumulative operating cash drawdown on the selected 60-month path.",
      "2. Convert drawdown relative to the starting cash buffer into a stress index; raise the token reserve allocation as stress rises.",
      "3. Disable creator allocation when ending cash or cumulative operating profit is non-positive, or stress is at least 0.5.",
      "4. Split the remaining participant pool between employees and community in proportion to headcount × assumed contribution weight, equalizing per-person tokens per contribution point.",
      "5. Assign the remaining bounded pools to shareholders and executives, then normalize rounding so the total is exactly 100%.","",
      "## Limitations","",
      "- The 15% shareholder and 5% executive rates, reserve range, stress thresholds and contribution weights are experiment parameters, not approved rates.",
      "- Equal contribution-point rewards are a mathematical rule, not proof of fairness; real roles, work, eligibility and governance data are required.",
      "- Token reserve is not operating cash. The optimizer uses cash-path stress only as a signal to adjust the separate token reserve percentage.",
      "- No market price, liquidity, legal/tax model, equity, dividend, voting right, minting, wallet or real payout is modeled.",
      "- A future version should compare alternative guardrails and objective functions before any rate is adopted.",""]
    (out/"results-v05-auto-balance.md").write_text("\n".join(lines), encoding="utf-8")
    summary={"cases":len(rows),"all_rate_sets_sum_to_100":all(abs(r["rate_sum_percent"]-100)<1e-6 for r in rows),
      "creator_enabled_cases":sum(r["creator_profit_share_enabled"] for r in rows),
      "min_reserve_rate":min(r["reserve_rate_percent"] for r in rows),
      "max_reserve_rate":max(r["reserve_rate_percent"] for r in rows)}
    print(json.dumps(summary, indent=2))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=Path("tokenomics-v05-results"))
    args=parser.parse_args(); write_outputs(matrix(), args.out_dir)

if __name__=="__main__": main()
