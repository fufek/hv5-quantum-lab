# Market resilience v0.7 — analytical reproduction

Commit under test: 4b84cc30bb2f77b07ded6e7d17256bab8d3ec681.
108 parameter combinations: demand 0/100/500/1000; concentration 10/50/90%; shock 0/50/100%; depth 500/1000/5000. Ten waves, 10,000 token reference position, price 1 abstract unit, impact 0.1, initial bids zero. Results independently calculated from the checked-in equations; CI test status must be checked separately.

For concentration 50%, shock 50%, depth 1000:

| Demand per wave | Sold | Unsold | Proceeds | Last price |
|---:|---:|---:|---:|---:|
|0|0|7500|0|N/A|
|100|1000|6500|951.63|0.904837|
|500|5000|2500|3934.69|0.606531|
|1000|7500|0|5276.33|0.472367|

All 27 zero-demand combinations have zero sales and zero proceeds. For 90% concentration, full whale shock, demand 1000, sold 5500 and unsold 4500 across all depths. Last prices: depth 500 = 0.332871, 1000 = 0.576950, 5000 = 0.895834.

Limitations: unfilled offers are not retried; demand is exogenous and price independent; depth is a reference impact parameter rather than actual book liquidity. Concentration affects the tested shock, not a fully modeled ownership distribution. No market forecast or real token.
