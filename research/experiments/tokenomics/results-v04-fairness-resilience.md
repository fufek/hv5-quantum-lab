# Tokenomics fairness & resilience v0.4 — verified findings

**Status: GitHub Actions passed.** Run [52979802162](https://github.com/fufek/hv5-quantum-lab/actions/runs/52979802162) generated the final 11,664-case matrix and passed all 8 unit tests. CSV, JSON and Markdown outputs are attached to the run as artifact `tokenomics-fairness-resilience-v04`.

## What was tested

- 4 economic paths × 3 allocation profiles × 3 activity levels × 3 paired population assumptions × 2 initial cash-buffer sizes × 3 creator profit-share rates × 3 cumulative caps × 3 illustrative token values × 2 payout priorities = **11,664 cases**.
- Employee and community awards per person, plus an assumption-driven contribution-normalized comparison.
- Cash reserve runway separately from the token reserve allocation.
- Creator token allocation plus profit-share, with earned/accrued amounts separated from cash actually paid.
- Profit-share paid before restoring the reserve target versus profit-share paid only from cash above the six-month reserve target.

## Reserve findings

The model assumes an initial cash buffer of 3 or 6 months of initial operating costs and a six-month operating reserve target.

| Economic path | Initial cash buffer | Insolvent cases in this setting | Worst modeled cash balance |
|---|---:|---:|---:|
| downturn_recovery | 3 months | 100% | -43,811.59 |
| downturn_recovery | 6 months | 100% | -16,811.59 |
| loss_then_recovery | 3 months | 100% | -10,170.41 |
| loss_then_recovery | 6 months | 0% | +16,829.59 |
| steady_growth | 3 or 6 months | 0% | positive |
| volatile | 3 or 6 months | 0% | positive |

The percentages above refer to the tested combinations within each path/buffer setting, not a probability forecast. In the downturn/recovery path, even a six-month starting cash buffer was exhausted. The reserve-gated creator payout did not prevent insolvency because the operating losses alone were too large. It did reduce or defer creator cash payouts. The token reserve pool (12–22% of supply) is not cash and cannot cover these losses without a separate liquidity mechanism, which is not modeled.

## Distribution fairness — illustrative population example

For 25 employees and 500 active community members, base activity, and the balanced allocation:

- Employee pool: 20,000,000 tokens → **800,000 tokens per employee**.
- Community pool: 35,000,000 tokens → **70,000 tokens per active member**.
- Community per-person award is **8.75%** of the employee per-person award.
- With an assumed community contribution weight of 0.5 versus 1.0 for an employee, the contribution-normalized ratio is **17.5%**.

Across the tested profiles in this population example, the community per-person award was 7.5–10% of the employee award. This is not a fairness verdict: real role definitions, eligibility, hours, contribution, retention, responsibility and governance rules are needed before judging proportionality.

## Creator double-compensation sensitivity

For the same 25-employee/500-member balanced example, with an illustrative token value of 0.01 abstract value units per token:

- Creator token allocation: 5,000,000 tokens → 50,000 notional units.
- Employee average token allocation: 800,000 tokens → 8,000 notional units.
- Community average: 70,000 tokens → 700 notional units.
- Creator token allocation alone is therefore 6.25× one employee's average and 71.43× one community member's average under these assumptions.
- With a 5% creator profit-share and no cap in steady growth, creator profit-share accrued 16,134.54 units. Combined notional creator compensation becomes 66,134.54 units: 8.27× the employee average and 94.48× the community average.
- With a 5,000-unit cap, combined notional creator compensation becomes 55,000 units: 6.88× the employee average and 78.57× the community average.

These ratios are intentionally a warning signal for review, not proof of unfairness: the token value, population sizes, roles and contribution assumptions are hypothetical. Token value is not a market price or a promise of liquidity.

## Safeguards and interpretation

- Profit-share is accrued only from positive monthly operating profit, and the cumulative cap applies to earned/accrued share.
- Cash paid is separately limited to available cash; unpaid accrued share remains a liability, not a cash payment.
- The reserve-gated policy pays only from cash above the six-month target.
- No tested capped case exceeded its cap.
- No real token, wallet, payment, equity, dividend, voting right or financial return is created. All figures are abstract simulation units.
- The model omits taxes, financing, capital expenditure, working-capital timing, unexpected liabilities, real headcounts and legally enforceable compensation rights.
