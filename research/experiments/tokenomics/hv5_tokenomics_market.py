#!/usr/bin/env python3
"""Hypothetical token valuation, vesting and AMM liquidity stress model. Research only."""
from __future__ import annotations
import argparse, csv, json
from pathlib import Path
from hv5_tokenomics_auto_balance import matrix, SUPPLY

PRICES = (0.001, 0.01, 0.10)          # PLN per token; hypothetical marks only
QUOTE_LIQUIDITY = (10_000, 100_000, 1_000_000)  # PLN on one side of a synthetic pool
SELL_FRACTIONS = (0.10, 0.50, 1.00)
VESTING_MONTHS = {"employees": 48, "community": 60, "shareholders": 60,
                  "executive": 60, "creator": 60}
GROUPS = tuple(VESTING_MONTHS)

def unlocked_tokens(total: float, month: int, vesting: int) -> float:
    return total * min(1.0, month / vesting)

def amm_sell(token_reserve: float, quote_reserve: float, tokens_in: float):
    """Constant-product x*y=k sell; returns quote proceeds and updated reserves."""
    if tokens_in <= 0:
        return 0.0, token_reserve, quote_reserve
    k = token_reserve * quote_reserve
    new_token_reserve = token_reserve + tokens_in
    new_quote_reserve = k / new_token_reserve
    proceeds = quote_reserve - new_quote_reserve
    return proceeds, new_token_reserve, new_quote_reserve

def simulate_case(case, price, quote_liquidity, sell_fraction):
    allocations = {g: SUPPLY * case[f"{g}_rate_percent"] / 100 for g in GROUPS}
    token_reserve = quote_liquidity / price
    quote_reserve = float(quote_liquidity)
    proceeds_by_group = {g: 0.0 for g in GROUPS}
    sold_by_group = {g: 0.0 for g in GROUPS}
    for month in range(1, 61):
        month_unlocks = {}
        for group in GROUPS:
            vesting = VESTING_MONTHS[group]
            unlocked_now = unlocked_tokens(allocations[group], month, vesting)
            unlocked_before = unlocked_tokens(allocations[group], month - 1, vesting)
            month_unlocks[group] = max(0.0, unlocked_now - unlocked_before) * sell_fraction
        total_to_sell = sum(month_unlocks.values())
        proceeds, token_reserve, quote_reserve = amm_sell(token_reserve, quote_reserve, total_to_sell)
        if total_to_sell:
            for group, amount in month_unlocks.items():
                sold_by_group[group] += amount
                proceeds_by_group[group] += proceeds * amount / total_to_sell
    rows = []
    for group in GROUPS:
        total = allocations[group]
        unlocked = unlocked_tokens(total, 60, VESTING_MONTHS[group])
        nominal = total * price
        unlocked_nominal = unlocked * price
        rows.append({
            "economic_path": case["economic_path"], "employees": case["employees"],
            "community_active_members": case["community_active_members"],
            "community_weight": case["community_contribution_weight_assumption"],
            "cash_buffer_months": case["initial_cash_buffer_months"],
            "group": group, "allocation_rate_percent": case[f"{group}_rate_percent"],
            "allocated_tokens": round(total, 6), "vesting_months": VESTING_MONTHS[group],
            "unlocked_tokens_60m": round(unlocked, 6), "price_pln": price,
            "nominal_allocation_pln": round(nominal, 6),
            "unlocked_nominal_value_pln": round(unlocked_nominal, 6),
            "quote_liquidity_pln": quote_liquidity, "sell_fraction_of_unlocks": sell_fraction,
            "tokens_sold": round(sold_by_group[group], 6),
            "simulated_sale_proceeds_pln": round(proceeds_by_group[group], 6),
            "remaining_unlocked_tokens": round(max(0.0, unlocked - sold_by_group[group]), 6),
            "final_pool_price_pln": round(quote_reserve / token_reserve, 12),
            "price_change_percent": round(((quote_reserve / token_reserve) / price - 1) * 100, 6),
        })
    return rows

def run_matrix():
    output = []
    for case in matrix():
        for price in PRICES:
            for liquidity in QUOTE_LIQUIDITY:
                for sell_fraction in SELL_FRACTIONS:
                    output.extend(simulate_case(case, price, liquidity, sell_fraction))
    return output

def write_outputs(rows, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "tokenomics_market_v06.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary = {
        "rows": len(rows), "prices_pln": list(PRICES),
        "quote_liquidity_pln": list(QUOTE_LIQUIDITY),
        "sell_fractions": list(SELL_FRACTIONS),
        "groups": list(GROUPS),
        "all_proceeds_nonnegative": all(r["simulated_sale_proceeds_pln"] >= 0 for r in rows),
        "all_remaining_tokens_nonnegative": all(r["remaining_unlocked_tokens"] >= -1e-6 for r in rows),
        "note": "All values hypothetical. AMM is a toy constant-product model, not a live venue or executable quote."
    }
    (out_dir / "tokenomics_market_v06_summary.json").write_text(json.dumps(summary, indent=2)+"\n", encoding="utf-8")
    # Compact representative report: 25 employees, 500 community, 0.5 weight, six-month buffer.
    sample = [r for r in rows if r["economic_path"] == "steady_growth" and r["employees"] == 25
              and r["community_active_members"] == 500 and r["community_weight"] == 0.5
              and r["cash_buffer_months"] == 6 and r["sell_fraction_of_unlocks"] == 0.5]
    lines = ["# HV5 Token Valuation, Vesting & Simulated Market v0.6", "",
      "**Research-only: no real token, market, order, payment, wallet, price feed or financial right exists.**", "",
      f"- Generated rows: {len(rows):,}.",
      "- Prices tested: 0.001 PLN, 0.01 PLN, 0.10 PLN per token (assumptions, not market prices).",
      "- Synthetic quote-side liquidity: 10,000 PLN, 100,000 PLN, 1,000,000 PLN.",
      "- Sell pressure: 10%, 50%, 100% of each month's newly unlocked tokens.",
      "- Vesting: employees 48 months; community, shareholders, executives and creator 60 months.",
      "- Reserve is excluded from circulating allocations and remains locked.",
      "- AMM: constant-product x*y=k; no fees, arbitrage, external buyers, market makers, slippage protection or real order book.", "",
      "## Representative nominal values and simulated proceeds", "",
      "Steady-growth path; 25 employees; 500 community members; contribution weight 0.5; 6-month cash buffer; 50% of monthly unlocks offered for sale.", "",
      "| Price | Liquidity | Group | Allocation PLN | Sale proceeds PLN | Price change |",
      "|---:|---:|---|---:|---:|---:|"]
    for r in sample:
        lines.append(f"| {r['price_pln']:.3f} | {r['quote_liquidity_pln']:,} | {r['group']} | {r['nominal_allocation_pln']:,.2f} | {r['simulated_sale_proceeds_pln']:,.2f} | {r['price_change_percent']:.2f}% |")
    lines += ["", "## Interpretation", "",
      "- Nominal allocation value is token count multiplied by the assumed starting price; it is not cash income.",
      "- Sale proceeds are an illustrative AMM output under the selected sell pressure and synthetic liquidity.",
      "- The same sale pressure can cause severe price impact when liquidity is shallow; proceeds cannot be inferred from nominal valuation.",
      "- Vesting limits the amount unlocked over time; it does not guarantee buyers or an exit.",
      "- The model omits legal, tax, compliance, market manipulation, real demand, fees, volatility and counterparty risks.",
      "- No market should be launched from these results. A real venue would require separate legal, security, governance and explicit user approval.", ""]
    (out_dir / "results-v06-market.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(summary, indent=2))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=Path("tokenomics-v06-results"))
    args = parser.parse_args()
    write_outputs(run_matrix(), args.out_dir)

if __name__ == "__main__":
    main()
