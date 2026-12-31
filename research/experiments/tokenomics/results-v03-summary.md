# Tokenomics stress matrix v0.3 — observed results

**Status: simulation passed in GitHub Actions.** This report summarizes the 324-case artifact produced by run [52978957051](https://github.com/fufek/hv5-quantum-lab/actions/runs/52978957051). The full CSV and JSON matrices are attached to that run as artifact `tokenomics-stress-matrix-v03`.

## Verification

- 324 combinations completed: 4 economic paths × 3 allocation profiles × 3 activity levels × 3 creator rates × 3 cumulative caps.
- 7 stress tests passed.
- Output files: CSV, JSON, Markdown.
- No paid infrastructure or third-party Python packages.

## Economic stress observations

| Economic path | Loss-making months | Positive-profit months |
|---|---:|---:|
| steady_growth | 0 | 60 |
| downturn_recovery | 35 | 25 |
| loss_then_recovery | 27 | 33 |
| volatile | 20 | 40 |

Creator profit-share is zero in every loss-making month. Across all cases with a cumulative cap, the accrued amount never exceeded the selected 2,500 or 5,000 abstract-unit cap. In the steady-growth path, uncapped 5% share accrued 16,134.54 abstract units; a 5,000 cap constrained it to 5,000.

## Allocation and reserve observations

| Profile | Employees | Shareholders | Community | Executive | Creator | Ring-fenced reserve |
|---|---:|---:|---:|---:|---:|---:|
| balanced | 20% | 20% | 35% | 8% | 5% | 12% |
| community | 20% | 15% | 40% | 8% | 5% | 12% |
| reserve_protect | 20% | 15% | 30% | 8% | 5% | 22% |

- Reserve remains unissued and protected in every case: 12,000,000 or 22,000,000 units depending on profile.
- At low community activity (0.5x), only half of the community pool is released over 60 months; the rest remains unissued.
- At base activity (1.0x), the community schedule completes over 60 months.
- At high activity (1.5x), the community schedule accelerates and completes by month 40; the pool size does not increase.
- Other participant vesting schedules are unchanged by community activity.

## Interpretation

The simulation demonstrates that the mechanics can coexist arithmetically: employee and community allocations vest, reserve remains ring-fenced, and creator profit-share is limited by positive monthly net profit and an optional cumulative cap. It does **not** establish that any percentage is fair, commercially sustainable, legally appropriate, or affordable for a real project. No token, payment, financial right, equity, dividend, voting right, or return is created. All figures are abstract assumptions, not currency, forecasts, or promises.
