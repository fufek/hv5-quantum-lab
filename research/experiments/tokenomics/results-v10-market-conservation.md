# Market conservation v0.10 — test and stress results

Branch: `experiment/tokenomics-market-conservation-v10`
Base snapshot: v0.9 commit `b13e6858feec06052e776c84c3afb134a9246e85`

## Scope
Research-only correction of the v0.9 market accounting. Buyer spend and seller proceeds now use the same integrated exponential price-impact curve. Affordable fill is solved against that curve, so buyers cannot spend more than available cash. The report explicitly accounts for all offered supply, including repeated whale-shock waves.

## Local verification
- 10 unit-test methods passed in a local rerun after review hardening (10 passed, 0 failures, 0 errors), including four additional invalid-parameter assertions.
- Checks: seeded reproducibility; buyer-spend/seller-proceeds conservation; cash affordability; zero capital; delayed response; zero demand; total supply accounting; impact-curve integral; zero-impact linear case; invalid inputs.
- Independent review found missing validation for non-finite depth and non-integer period/lag values. These inputs are now rejected and regression assertions were added. The updated model and tests were rerun locally. GitHub Actions has not yet been observed for this branch; do not describe this as CI-verified.

## 1,536-case stress matrix
Cartesian product: 2 seeds × 4 demand levels × 3 volatility levels × 2 response lags × 2 initial cash levels × 2 monthly budgets × 2 concentration levels × 2 shock fractions × 2 impact depths = 1,536 scenarios. Each case runs up to 36 periods.

- Scenarios: 1,536.
- Cleared backlog within 36 periods: 600.
- Sold zero: 672.
- Mean sold: 4,148.75.
- Mean remaining backlog: 5,851.25.
- Mean offered supply: 10,000.00.
- Maximum absolute difference between buyer spend and seller proceeds: 0.00.

### Results by baseline demand

| Baseline demand | Mean sold | Mean backlog | Cleared |
|---:|---:|---:|---:|
| 0 | 0.00 | 10,000.00 | 0 / 384 |
| 100 | 2,193.25 | 7,806.75 | 72 / 384 |
| 500 | 7,146.82 | 2,853.18 | 252 / 384 |
| 1,000 | 7,254.91 | 2,745.09 | 276 / 384 |

## Supply accounting
The recurring wave generator intentionally adds whale shocks every six periods. Thus offered supply is not always the nominal 10,000: for concentration 90% and shock fraction 50%, it is 19,000 (1,000 base flow + four 4,500 shock waves). The full matrix averages 10,000 offered units because it balances both concentration and shock settings. This is now reported as total offered supply rather than hidden inside a nominal baseline.

## Interpretation and limitations
The conservation invariant is satisfied by construction: buyer spend equals seller proceeds, with no modeled fees. Monthly budget replenishment is added after each period; initial buyer cash and monthly budget are finite. The model remains a stylized single-buyer aggregate with deterministic seeded stochastic demand. It omits multiple independent buyers, fees, queue priority, order cancellation, outside markets, arbitrage and endogenous budget decisions. Units are abstract, not PLN; no price is a market quote.

Research only: no real token, issuance, wallet, exchange, payment, financial right or transaction. No paid infrastructure or VPS used.
