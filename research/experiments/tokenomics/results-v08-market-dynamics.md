# Market dynamics v0.8 — verified run

GitHub Actions run: 53127050445 (SUCCESS); six unit tests passed; 324 CSV rows generated.
Artifact: market-dynamics-v08, ID 18397160699, 30-day retention.

## Matrix
4 base-demand levels (0, 100, 500, 1000) × 3 elasticities (0, 0.5, 1.5) × 3 concentration levels (10%, 50%, 90%) × 3 shock fractions (0%, 50%, 100%) × 3 impact depths (500, 1000, 5000) = 324 cases. 36 periods maximum.

## Aggregate results
- Zero demand: 81 cases; zero sold and zero proceeds in every case; average remaining backlog 7,500.
- 180/324 cases clear the offered backlog within the horizon.
- Mean sold by base demand: 0 → 0; 100 → 4,065.16; 500 → 7,500; 1000 → 7,500.
- Mean backlog by base demand: 0 → 7,500; 100 → 3,434.85; 500/1000 → 0.
- Mean ending price by depth: 500 → 0.491; 1000 → 0.669; 5000 → 0.915.
- Mean sold by shock fraction: 0 → 3,300.01; 0.5 → 4,839.71; 1 → 6,159.15. Higher shock fraction also increases offered supply; these are not like-for-like supply comparisons.
- Highest sold example: base demand 500, elasticity 0.5, concentration 10%, shock 100%, depth 5000; 10,000 sold, backlog 0, proceeds 9,063.46, ending price 0.81873, cleared in 20 periods.

## Interpretation and limitations
The zero-buyer case is genuinely unsellable in this model. Persistent backlog is retried in later periods; price declines increase modeled demand through constant-elasticity demand. Still, this is a stylized deterministic model: no strategic buyer behavior, outside market, fees, stochastic arrivals, queue priority, order cancellation, arbitrage, or replenishing liquidity pool. Depth is an impact scale, not a quoted cash balance. Base demand is an abstract token quantity at reference price. Proceeds are abstract model units, not PLN or realizable cash.

Research only. No real token, wallet, exchange, payment, financial right or transaction.