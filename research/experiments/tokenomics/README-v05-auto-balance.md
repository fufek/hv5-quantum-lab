# Tokenomics Auto-Balance v0.5

Research-only extension on the v0.4 experiment branch. No real token, compensation, payment or financial right is created.

## Purpose
Instead of manually selecting allocation percentages, this experiment derives rates for employees, community, shareholders, executives, creator and reserve from each scenario's inputs. The six percentages always sum to 100%.

## Rule
- The 60-month operating path estimates peak cumulative cash drawdown relative to the initial cash buffer.
- The resulting stress index adjusts the token reserve pool from 12% to 30%.
- Creator allocation is 0%, 2.5% or 5%; it is disabled when ending cash or cumulative operating profit is non-positive, or when stress is at least 0.5.
- Shareholder and executive pools are fixed at 15% and 5% solely as bounded comparison assumptions.
- The remaining pool is split between employees and community proportional to headcount multiplied by assumed contribution weight. This equalizes per-person token units per contribution point by construction.

## Scenario matrix
4 economic paths × 3 employee counts × 3 community counts × 3 community contribution weights × 2 starting cash buffers = 216 cases.

## Run
```bash
python hv5_tokenomics_auto_balance.py --out-dir tokenomics-v05-results
python -m unittest -v test_tokenomics_auto_balance.py
```

All rates and thresholds are experimental parameters, not final policy. Equalized mathematical ratios do not prove social fairness. Real eligibility, roles, contribution measurements, governance, legal/tax treatment and operating data are absent. The token reserve is not cash. No market price, liquidity, minting, wallet, transfer or real payout is modeled.
