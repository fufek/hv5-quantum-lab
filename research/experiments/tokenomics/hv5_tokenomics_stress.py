#!/usr/bin/env python3
"""Stress-test tokenomics under changing economics; research-only, no real assets."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

MONTHS = 60
VESTING = {"employees": 48, "shareholders": 60, "community": 60,
           "executive": 60, "creator": 60}
PROFILES = {
    "balanced": {"employees": 20, "shareholders": 20, "community": 35,
                 "executive": 8, "creator": 5, "reserve": 12},
    "community": {"employees": 20, "shareholders": 15, "community": 40,
                  "executive": 8, "creator": 5, "reserve": 12},
    "reserve_protect": {"employees": 20, "shareholders": 15, "community": 30,
                        "executive": 8, "creator": 5, "reserve": 22},
}
ACTIVITY = {"low": 0.5, "base": 1.0, "high": 1.5}
CREATOR_RATES = (0.0, 2.5, 5.0)
CREATOR_CAPS = (None, 2500.0, 5000.0)


def economics(path: str) -> list[tuple[float, float]]:
    values = []
    revenue, costs = 10000.0, 8500.0
    for month in range(1, MONTHS + 1):
        if path == "steady_growth":
            revenue *= 1.02 if month > 1 else 1.0
            costs *= 1.015 if month > 1 else 1.0
        elif path == "downturn_recovery":
            if month <= 15:
                revenue, costs = 10000.0 * (0.97 ** (month - 1)), 9000.0 * (1.01 ** (month - 1))
            else:
                revenue *= 1.025
                costs *= 1.005
        elif path == "loss_then_recovery":
            if month == 1:
                revenue, costs = 8000.0, 9000.0
            elif month <= 20:
                revenue *= 1.005
                costs *= 1.01
            else:
                revenue *= 1.035
                costs *= 1.005
        elif path == "volatile":
            revenue = 10000.0 * (1.18 if month % 6 in (1, 2) else 0.82 if month % 6 in (3, 4) else 1.0)
            costs = 9000.0 * (1.02 if month % 4 else 0.96)
        else:
            raise ValueError(f"unknown economic path: {path}")
        values.append((round(revenue, 6), round(costs, 6)))
    return values


def run_case(path: str, profile: str, activity: str, creator_rate: float,
             creator_cap: float | None, max_supply: float = 100_000_000) -> dict:
    allocation = PROFILES[profile]
    if abs(sum(allocation.values()) - 100) > 1e-9:
        raise AssertionError("allocation profile must sum to 100%")
    pools = {role: max_supply * pct / 100 for role, pct in allocation.items()}
    released = {role: 0.0 for role in VESTING}
    activity_units = 0.0
    profit_share_total = 0.0
    monthly = []
    for month, (revenue, costs) in enumerate(economics(path), start=1):
        activity_units += ACTIVITY[activity]
        row = {"month": month}
        for role, pool in pools.items():
            if role == "reserve":
                continue
            elapsed = activity_units if role == "community" else float(month)
            target = pool * min(1.0, elapsed / VESTING[role])
            amount = max(0.0, target - released[role])
            released[role] = target
            row[role] = amount
        net = revenue - costs
        eligible_profit = max(0.0, net)
        share = eligible_profit * creator_rate / 100
        if creator_cap is not None:
            share = min(share, max(0.0, creator_cap - profit_share_total))
        profit_share_total += share
        row.update({"revenue": revenue, "operating_costs": costs, "net_profit": net,
                    "creator_profit_share": share,
                    "creator_profit_share_cumulative": profit_share_total})
        monthly.append(row)

    issued = sum(released.values())
    reserve_held = pools["reserve"]
    community_unreleased = pools["community"] - released["community"]
    return {
        "economic_path": path, "allocation_profile": profile, "activity": activity,
        "community_activity_multiplier": ACTIVITY[activity],
        "creator_profit_share_percent": creator_rate, "creator_profit_share_cap": creator_cap,
        "months": MONTHS, "max_supply": max_supply, "allocation_percent": allocation,
        "released_by_role": {k: round(v, 6) for k, v in released.items()},
        "issued_to_participants": round(issued, 6),
        "reserve_held_unissued": round(reserve_held, 6),
        "community_unreleased": round(max(0.0, community_unreleased), 6),
        "creator_profit_share_accrued": round(profit_share_total, 6),
        "loss_months": sum(1 for r in monthly if r["net_profit"] < 0),
        "positive_profit_months": sum(1 for r in monthly if r["net_profit"] > 0),
        "monthly": monthly,
        "notes": [
            "All figures are abstract simulation units, not currency, tokens, payments, or forecasts.",
            "Reserve is ring-fenced and excluded from participant issuance; no reserve spending is modeled.",
            "Creator profit-share accrues only on positive monthly net profit and is capped when configured.",
            "Shareholder allocation confers no equity, voting, dividend, or ownership rights.",
            "No blockchain, wallet, minting, transfer, market price, liquidity, tax, or legal model is included.",
        ],
    }


def run_matrix() -> list[dict]:
    cases = []
    for path in ("steady_growth", "downturn_recovery", "loss_then_recovery", "volatile"):
        for profile in PROFILES:
            for activity in ACTIVITY:
                for rate in CREATOR_RATES:
                    for cap in CREATOR_CAPS:
                        cases.append(run_case(path, profile, activity, rate, cap))
    return cases


def write_outputs(cases: list[dict], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    compact = [{k: v for k, v in case.items() if k not in ("monthly", "notes")} for case in cases]
    (out_dir / "tokenomics_stress_matrix.json").write_text(
        json.dumps(compact, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    fields = ["economic_path", "allocation_profile", "activity", "creator_profit_share_percent",
              "creator_profit_share_cap", "issued_to_participants", "reserve_held_unissued",
              "community_unreleased", "creator_profit_share_accrued", "loss_months",
              "positive_profit_months"]
    with (out_dir / "tokenomics_stress_matrix.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(compact)
    max_creator = max(cases, key=lambda x: x["creator_profit_share_accrued"])
    min_reserve = min(cases, key=lambda x: x["reserve_held_unissued"])
    lines = [
        "# HV5 Tokenomics Stress Matrix v0.3", "",
        "**Research-only simulation. No real cryptocurrency, payment, or financial value is created.**", "",
        f"- Cases: {len(cases)} (4 economic paths × 3 allocation profiles × 3 activity levels × 3 creator rates × 3 caps)",
        "- Horizon: 60 months; maximum supply: 100,000,000 abstract units.",
        "- Reserve is ring-fenced and never issued to participants in this experiment.",
        "- Creator share is calculated monthly only on positive net profit and respects the selected cumulative cap.", "",
        "## Economic paths", "",
        "| Path | Description |",
        "|---|---|",
        "| steady_growth | Revenue grows 2% monthly; costs grow 1.5%. |",
        "| downturn_recovery | 15-month downturn followed by gradual recovery. |",
        "| loss_then_recovery | Initial losses, extended weak period, then recovery. |",
        "| volatile | Repeating revenue and cost shocks. |",
        "", "## Allocation profiles", "",
        "| Profile | Employees | Shareholders | Community | Executive | Creator | Reserve |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, p in PROFILES.items():
        lines.append("| " + name + " | " + " | ".join(f"{p[k]}%" for k in
            ("employees", "shareholders", "community", "executive", "creator", "reserve")) + " |")
    lines += ["", "## Selected stress observations", "",
        f"- Highest modeled creator accrual: {max_creator['creator_profit_share_accrued']:,.2f} "
        f"({max_creator['economic_path']}, {max_creator['allocation_profile']}, "
        f"{max_creator['activity']}, {max_creator['creator_profit_share_percent']}%, "
        f"cap={max_creator['creator_profit_share_cap']}).",
        f"- Lowest reserve in the tested profiles: {min_reserve['reserve_held_unissued']:,.2f} units "
        f"({min_reserve['allocation_profile']}).",
        "- Full per-case results are in the CSV and JSON files.", "",
        "## Interpretation limits", ""]
    lines += [f"- {note}" for note in cases[0]["notes"]]
    (out_dir / "tokenomics_stress_matrix.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=Path("tokenomics-v03-results"))
    args = parser.parse_args()
    cases = run_matrix()
    write_outputs(cases, args.out_dir)
    print(json.dumps({"cases": len(cases), "output_dir": str(args.out_dir),
                      "max_creator_accrual": max(c["creator_profit_share_accrued"] for c in cases),
                      "reserve_profiles": {k: v["reserve"] for k, v in PROFILES.items()}}, indent=2))


if __name__ == "__main__":
    main()
