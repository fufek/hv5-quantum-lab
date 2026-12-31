#!/usr/bin/env python3
"""Research-only token allocation and profit-share simulator; no real token or money."""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
from typing import Any

DEFAULT_ALLOCATIONS = {
    "employees": 20.0,
    "shareholders": 20.0,
    "community": 40.0,
    "executive": 10.0,
    "creator": 5.0,
    "reserve": 5.0,
}
DEFAULT_MONTHS = {
    "employees": 48,
    "shareholders": 60,
    "community": 60,
    "executive": 60,
    "creator": 60,
    "reserve": 60,
}
SCENARIOS = {"low": 0.5, "base": 1.0, "high": 1.5}


def _finite_number(name: str, value: Any, *, minimum: float = 0.0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    number = float(value)
    if not math.isfinite(number) or number < minimum:
        raise ValueError(f"{name} must be finite and >= {minimum}")
    return number


def _positive_integer(name: str, value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def simulate(
    max_supply: float = 100_000_000,
    months: int = 60,
    scenario: str = "base",
    allocations: dict[str, float] | None = None,
    vesting_months: dict[str, int] | None = None,
    monthly_revenue: float = 0.0,
    monthly_operating_costs: float = 0.0,
    creator_profit_share_percent: float = 0.0,
    creator_profit_share_cap: float | None = None,
) -> dict[str, Any]:
    """Model capped token vesting plus an independent share of positive net profit.

    Monetary-looking inputs are abstract simulation units only. No payments occur.
    """
    max_supply = _finite_number("max_supply", max_supply, minimum=0.0)
    months = _positive_integer("months", months)
    monthly_revenue = _finite_number("monthly_revenue", monthly_revenue)
    monthly_operating_costs = _finite_number("monthly_operating_costs", monthly_operating_costs)
    creator_profit_share_percent = _finite_number(
        "creator_profit_share_percent", creator_profit_share_percent
    )
    if creator_profit_share_percent > 100:
        raise ValueError("creator_profit_share_percent must be <= 100")
    if creator_profit_share_cap is not None:
        creator_profit_share_cap = _finite_number(
            "creator_profit_share_cap", creator_profit_share_cap
        )
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario: {scenario}")

    allocation = dict(DEFAULT_ALLOCATIONS if allocations is None else allocations)
    vesting = dict(DEFAULT_MONTHS if vesting_months is None else vesting_months)
    if set(allocation) != set(DEFAULT_ALLOCATIONS):
        raise ValueError("allocation roles must be: " + ", ".join(DEFAULT_ALLOCATIONS))
    allocation = {
        role: _finite_number(f"allocation[{role}]", value)
        for role, value in allocation.items()
    }
    if abs(sum(allocation.values()) - 100.0) > 1e-8:
        raise ValueError("allocation percentages must sum to 100")
    if set(vesting) != set(allocation):
        raise ValueError("each allocation role needs a vesting duration")
    vesting = {role: _positive_integer(f"vesting_months[{role}]", value)
               for role, value in vesting.items()}

    factor = SCENARIOS[scenario]
    pools = {role: max_supply * pct / 100.0 for role, pct in allocation.items()}
    released = {role: 0.0 for role in allocation}
    creator_profit_share_accrued = 0.0
    rows = []
    cumulative = 0.0

    for month in range(1, months + 1):
        row: dict[str, float | int] = {"month": month}
        for role, pool in pools.items():
            multiplier = factor if role == "community" else 1.0
            target_released = pool * min(1.0, month * multiplier / vesting[role])
            amount = max(0.0, target_released - released[role])
            released[role] = target_released
            row[role] = amount

        issued = sum(float(row[role]) for role in pools)
        # Floating-point summation can overshoot the hard cap by a few ulps.
        issued = min(issued, max(0.0, max_supply - cumulative))
        cumulative = min(max_supply, cumulative + issued)
        # Snap negligible floating-point residue to the exact hard cap.
        residue = max(0.0, max_supply - cumulative)
        if residue <= max_supply * 1e-12:
            issued += residue
            cumulative = max_supply
        net_profit = max(0.0, monthly_revenue - monthly_operating_costs)
        profit_share = net_profit * creator_profit_share_percent / 100.0
        if creator_profit_share_cap is not None:
            profit_share = min(
                profit_share,
                max(0.0, creator_profit_share_cap - creator_profit_share_accrued),
            )
        creator_profit_share_accrued += profit_share
        row.update({
            "issued_this_month": issued,
            "cumulative_issued": cumulative,
            "remaining_unissued": max(0.0, max_supply - cumulative),
            "modeled_revenue": monthly_revenue,
            "modeled_operating_costs": monthly_operating_costs,
            "modeled_net_profit": net_profit,
            "creator_profit_share_accrued_this_month": profit_share,
            "creator_profit_share_cumulative": creator_profit_share_accrued,
        })
        rows.append(row)

    return {
        "schema": "hv5.tokenomics_simulation.v02",
        "mode": "illustrative_research_only_no_real_token_or_money",
        "scenario": scenario,
        "community_activity_multiplier": factor,
        "max_supply": max_supply,
        "months_simulated": months,
        "allocation_percent": allocation,
        "vesting_months": vesting,
        "released_by_role": {role: round(value, 6) for role, value in released.items()},
        "issued_total": round(cumulative, 6),
        "remaining_unissued": round(max(0.0, max_supply - cumulative), 6),
        "creator_token_allocation_percent": allocation["creator"],
        "creator_tokens_accrued": released["creator"],
        "modeled_monthly_revenue": monthly_revenue,
        "modeled_monthly_operating_costs": monthly_operating_costs,
        "modeled_monthly_net_profit": max(0.0, monthly_revenue - monthly_operating_costs),
        "creator_profit_share_percent": creator_profit_share_percent,
        "creator_profit_share_cap": creator_profit_share_cap,
        "creator_profit_share_accrued": creator_profit_share_accrued,
        "caveats": [
            "All allocations, vesting periods, revenue, costs, and profit-share rates are illustrative parameters.",
            "Creator token allocation is not cash profit, revenue, or a guaranteed return.",
            "The separate creator profit-share is a hypothetical accounting model, not a payment or legal entitlement.",
            "No token is minted, transferred, priced, or redeemable.",
            "Shareholder tokens do not represent equity, voting rights, dividends, or legal ownership.",
            "Only positive modeled net profit is eligible; losses produce zero creator profit-share.",
            "No market price, liquidity, tax, legal, or investment-return model is included.",
        ],
        "monthly": rows,
    }


def write_outputs(result: dict[str, Any], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "tokenomics_simulation.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    fields = [
        "month", "employees", "shareholders", "community", "executive", "creator",
        "reserve", "issued_this_month", "cumulative_issued", "remaining_unissued",
        "modeled_revenue", "modeled_operating_costs", "modeled_net_profit",
        "creator_profit_share_accrued_this_month", "creator_profit_share_cumulative",
    ]
    with (out_dir / "tokenomics_monthly.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(result["monthly"])

    lines = [
        "# HV5 Tokenomics Simulator v0.2",
        "",
        "**Research-only model. No real cryptocurrency, payment, or financial value is created.**",
        "",
        f"- Scenario: {result['scenario']} (community multiplier {result['community_activity_multiplier']}x)",
        f"- Maximum supply: {result['max_supply']:,.0f} units",
        f"- Simulated period: {result['months_simulated']} months",
        f"- Total token units released: {result['issued_total']:,.2f}",
        f"- Token units remaining: {result['remaining_unissued']:,.2f}",
        f"- Creator token units accrued: {result['creator_tokens_accrued']:,.2f}",
        f"- Modeled creator profit-share accrued: {result['creator_profit_share_accrued']:,.2f} abstract units",
        "",
        "## Token allocation assumptions",
        "",
        "| Pool | Allocation | Vesting | Released |",
        "|---|---:|---:|---:|",
    ]
    for role, pct in result["allocation_percent"].items():
        lines.append(
            f"| {role} | {pct:.2f}% | {result['vesting_months'][role]} months | "
            f"{result['released_by_role'][role]:,.2f} |"
        )
    lines += [
        "",
        "## Separate modeled profit-share",
        "",
        f"- Monthly modeled revenue: {result['modeled_monthly_revenue']:,.2f} abstract units",
        f"- Monthly modeled operating costs: {result['modeled_monthly_operating_costs']:,.2f} abstract units",
        f"- Monthly modeled net profit: {result['modeled_monthly_net_profit']:,.2f} abstract units",
        f"- Creator profit-share rate: {result['creator_profit_share_percent']:.2f}%",
        f"- Creator profit-share cap: {result['creator_profit_share_cap']}",
        "",
        "## Limitations",
        "",
    ] + [f"- {item}" for item in result["caveats"]]
    (out_dir / "tokenomics_simulation.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-supply", type=float, default=100_000_000)
    parser.add_argument("--months", type=int, default=60)
    parser.add_argument("--scenario", choices=SCENARIOS, default="base")
    parser.add_argument("--monthly-revenue", type=float, default=0.0,
                        help="abstract monthly revenue units for the profit-share model")
    parser.add_argument("--monthly-operating-costs", type=float, default=0.0,
                        help="abstract monthly cost units for the profit-share model")
    parser.add_argument("--creator-profit-share-percent", type=float, default=0.0)
    parser.add_argument("--creator-profit-share-cap", type=float, default=None)
    parser.add_argument("--out-dir", type=Path, default=Path("tokenomics-v02-results"))
    args = parser.parse_args()
    result = simulate(
        max_supply=args.max_supply,
        months=args.months,
        scenario=args.scenario,
        monthly_revenue=args.monthly_revenue,
        monthly_operating_costs=args.monthly_operating_costs,
        creator_profit_share_percent=args.creator_profit_share_percent,
        creator_profit_share_cap=args.creator_profit_share_cap,
    )
    write_outputs(result, args.out_dir)
    print(json.dumps({key: result[key] for key in (
        "scenario", "issued_total", "remaining_unissued", "creator_tokens_accrued",
        "creator_profit_share_accrued",
    )}, indent=2))


if __name__ == "__main__":
    main()
