# Tokenomics stress experiment v0.3

This is an experimental extension of v0.2. It models changing monthly revenue, operating costs, economic downturns, losses, recovery, different community activity levels, alternative allocation profiles, and capped creator profit-share.

## What is tested

- 4 economic paths × 3 allocation profiles × 3 activity levels × 3 creator profit-share rates × 3 cumulative caps = **324 cases**.
- 60-month horizon and 100,000,000 abstract maximum supply.
- Creator profit-share is computed month by month only on positive net profit; loss months accrue zero.
- Reserve is ring-fenced: it is excluded from participant issuance and is not silently spent or redistributed.
- Community activity changes only the pace of community release, not its maximum pool.
- Employees vest over 48 months; other participant pools over 60 months.

## Allocation profiles (test assumptions only)

| Profile | Employees | Shareholders | Community | Executive | Creator | Reserve |
|---|---:|---:|---:|---:|---:|---:|
| balanced | 20% | 20% | 35% | 8% | 5% | 12% |
| community | 20% | 15% | 40% | 8% | 5% | 12% |
| reserve_protect | 20% | 15% | 30% | 8% | 5% | 22% |

Creator profit-share rates: 0%, 2.5%, 5%. Cumulative caps: none, 2,500, 5,000 abstract units. These are comparison settings, not a recommended or approved compensation policy.

## Run

```bash
python research/experiments/tokenomics/hv5_tokenomics_stress.py
python -m unittest discover -s research/experiments/tokenomics -p 'test_tokenomics_stress.py'
```

The GitHub Actions workflow runs the matrix and uploads CSV, JSON, and Markdown outputs as a 30-day artifact. It uses GitHub-hosted free-tier Actions; actual quota depends on the repository/account allowance.

## Important boundaries

No real cryptocurrency, smart contract, wallet, minting, transfer, payment, price, liquidity, or financial rights are created. All numbers are abstract research units, not currency or forecasts. Shareholder allocation grants no equity, voting, dividend, or ownership rights. The model is not legal, tax, investment, or compensation advice.
