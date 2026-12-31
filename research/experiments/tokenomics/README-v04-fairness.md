# Tokenomics fairness and resilience v0.4

Research-only extension of v0.3. No token, payment, compensation or financial right is created.

## Matrix

3,888 cases combine 4 economic paths, 3 allocation profiles, 3 activity levels, paired employee/community population assumptions, 2 initial cash-reserve sizes, 3 creator profit-share rates, 3 caps, 3 illustrative token values and 2 creator payout priorities.

## Questions tested

- Employee and community awards per person, and an assumption-driven contribution-normalized comparison.
- Operating cash reserve runway and insolvency risk, separately from the token reserve allocation.
- Creator token allocation plus profit-share, separating accrued profit-share from cash actually payable; combined notional comparisons use explicit assumed token values.
- The un-gated payout policy cannot pay more cash than is available; any unpaid earned share is reported as an accrued liability. The reserve-gated policy pays only cash above the six-month target.
- Profit-share paid before reserve restoration versus only from cash above a six-month operating reserve target.

## Critical distinction

The v0.3 reserve is a token allocation, not operating cash. v0.4 models a separate cash reserve initialized at 3 or 6 months of initial operating costs, with a six-month target. A token reserve cannot pay wages or operating losses without liquidity; no token sale or market is assumed.

## Run

```bash
python research/experiments/tokenomics/hv5_tokenomics_fairness.py
python -m unittest discover -s research/experiments/tokenomics -p 'test_tokenomics_fairness.py'
```

All counts, contribution weights and token values are hypothetical sensitivity inputs. Fairness cannot be inferred without real headcounts, eligibility, work contributions, responsibilities and agreed rules. Token-value assumptions are not market prices or forecasts. Cash runway excludes taxes, capital expenditure, working-capital timing, financing and unexpected liabilities. No legal, tax, investment or compensation advice is provided.
