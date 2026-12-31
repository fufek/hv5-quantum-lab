#!/usr/bin/env python3
"""Research-only token allocation and vesting simulator. No blockchain or monetary value."""
from __future__ import annotations
import argparse
import csv
import json
from pathlib import Path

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


def simulate(max_supply: float = 100_000_000, months: int = 60,
             scenario: str = "base", allocations: dict[str, float] | None = None,
             vesting_months: dict[str, int] | None = None) -> dict:
    """Release each pool linearly; community release responds to activity and is capped."""
    if max_supply <= 0 or months <= 0:
        raise ValueError("max_supply and months must be positive")
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario: {scenario}")
    allocation = dict(allocations or DEFAULT_ALLOCATIONS)
    vesting = dict(vesting_months or DEFAULT_MONTHS)
    if set(allocation) != set(DEFAULT_ALLOCATIONS):
        raise ValueError("allocation roles must be: " + ", ".join(DEFAULT_ALLOCATIONS))
    if any(v < 0 for v in allocation.values()) or abs(sum(allocation.values()) - 100.0) > 1e-8:
        raise ValueError("allocation percentages must be non-negative and sum to 100")
    if set(vesting) != set(allocation) or any(int(v) <= 0 for v in vesting.values()):
        raise ValueError("each role needs a positive vesting duration")
    factor = SCENARIOS[scenario]
    pools = {role: max_supply * pct / 100.0 for role, pct in allocation.items()}
    released = {role: 0.0 for role in allocation}
    rows = []
    cumulative = 0.0
    for month in range(1, months + 1):
        row = {"month": month}
        for role, pool in pools.items():
            scheduled = pool / int(vesting[role])
            if role == "community":
                scheduled *= factor
            amount = min(scheduled, pool - released[role])
            amount = max(0.0, amount)
            released[role] += amount
            row[role] = amount
        issued = sum(row[r] for r in pools)
        cumulative += issued
        row["issued_this_month"] = issued
        row["cumulative_issued"] = cumulative
        row["remaining_unissued"] = max_supply - cumulative
        rows.append(row)
    summary = {
        "schema": "hv5.tokenomics_simulation.v01",
        "mode": "illustrative_research_only_no_real_token",
        "scenario": scenario,
        "community_activity_multiplier": factor,
        "max_supply": max_supply,
        "months_simulated": months,
        "allocation_percent": allocation,
        "vesting_months": vesting,
        "released_by_role": released,
        "issued_total": cumulative,
        "remaining_unissued": max_supply - cumulative,
        "creator_share_of_max_supply_percent": allocation["creator"],
        "creator_tokens_accrued": released["creator"],
        "caveats": [
            "Percentages and vesting periods are experimental defaults, not approved economics.",
            "No token is minted, transferred, priced, or redeemable.",
            "Shareholder tokens do not represent equity, voting rights, dividends, or legal ownership.",
            "The activity multiplier only changes community releases; unused allocation remains unissued.",
            "No market price, liquidity, tax, legal, or investment-return model is included."
        ],
        "monthly": rows,
    }
    return summary


def write_outputs(result: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "tokenomics_simulation.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    fields = ["month", "employees", "shareholders", "community", "executive",
              "creator", "reserve", "issued_this_month", "cumulative_issued", "remaining_unissued"]
    with (out_dir / "tokenomics_monthly.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(result["monthly"])
    lines = [
        "# HV5 Tokenomics Simulator v0.1",
        "",
        "**Research-only simulation. No real cryptocurrency or financial value is created.**",
        "",
        f"- Scenario: {result['scenario']} (community multiplier {result['community_activity_multiplier']}x)",
        f"- Maximum supply: {result['max_supply']:,.0f} units",
        f"- Simulated period: {result['months_simulated']} months",
        f"- Total released: {result['issued_total']:,.2f}",
        f"- Remaining unissued: {result['remaining_unissued']:,.2f}",
        f"- Creator accrued: {result['creator_tokens_accrued']:,.2f} ({result['creator_share_of_max_supply_percent']}% allocation)",
        "",
        "## Allocation assumptions",
        "",
        "| Pool | Allocation | Vesting | Released |",
        "|---|---:|---:|---:|",
    ]
    for role, pct in result["allocation_percent"].items():
        lines.append(f"| {role} | {pct:.2f}% | {result['vesting_months'][role']} months | {result['released_by_role'][role]:,.2f} |")
    lines += ["", "## Limitations", ""] + [f"- {x}" for x in result["caveats"]]
    (out_dir / "tokenomics_simulation.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-supply", type=float, default=100_000_000)
    parser.add_argument("--months", type=int, default=60)
    parser.add_argument("--scenario", choices=SCENARIOS, default="base")
    parser.add_argument("--out-dir", type=Path, default=Path("tokenomics-v01-results"))
    args = parser.parse_args()
    result = simulate(args.max_supply, args.months, args.scenario)
    write_outputs(result, args.out_dir)
    print(json.dumps({k: result[k] for k in (
        "scenario", "issued_total", "remaining_unissued", "creator_tokens_accrued")}, indent=2))


if __name__ == "__main__":
    main()
