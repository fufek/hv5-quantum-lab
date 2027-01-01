# Market stochastic v0.9 — local verification and matrix design

Branch: experiment/tokenomics-market-stochastic-v09. Six unit-test assertions passed in a local Python 3.12-compatible execution. GitHub Actions execution has not yet been observed; workflow is committed but no run was returned, so this is not CI-verified.

## Matrix size
The workflow Cartesian product contains 1,536 cases (not 432): 2 seeds × 4 demand levels × 3 volatility levels × 2 response lags × 2 initial cash levels × 2 monthly budgets × 2 concentration levels × 2 shock fractions × 2 impact depths. Each case simulates up to 36 periods with 24 recurring sell-wave periods.

## Locally reproduced aggregate results
- 1,536 scenarios; 600 cleared the modeled sell backlog within 36 periods.
- 672 scenarios sold zero tokens (including all zero-demand cases and some capital-constrained cases).
- Average sold: 4,132.07 tokens; average remaining backlog: 5,867.93 tokens.
- At base demand 0: mean sold 0; mean backlog 10,000; no cases cleared.
- At base demand 100: mean sold 2,144.26; mean backlog 7,855.74; 72 cases cleared.
- At base demand 500: mean sold 7,133.00; mean backlog 2,867.00; 252 cases cleared.
- At base demand 1000: mean sold 7,251.02; mean backlog 2,748.98; 276 cases cleared.

## Model cautions
Demand is seeded lognormal noise around a baseline and delayed by a fixed number of periods. Buyers have a finite cash balance and monthly budget replenishment. Multiple recurring sell waves can create supply above the nominal total because the whale shock is added repeatedly; this is intentional stress supply, but should be made explicit in future reports. Price impact is stylized and buyer cash is debited at current marginal price while seller proceeds use an integrated impact curve, so cash debit and proceeds are not guaranteed to match. The model omits multiple independent buyers, fees, queue priority, external markets, order cancellation and endogenous budget decisions. Units are abstract, not PLN.

Research only. No real token, venue, wallet, payment, financial right or transaction.