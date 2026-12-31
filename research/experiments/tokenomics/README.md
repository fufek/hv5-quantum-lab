# Tokenomics experiment v0.1

This branch adds a **research-only token allocation simulator** to HV5. It is not a real token, smart contract, wallet, exchange listing, or offer of financial rights.

## Experimental default assumptions

| Pool | Share of maximum supply | Linear vesting |
|---|---:|---:|
| Employees | 20% | 48 months |
| Shareholders | 20% | 60 months |
| Community / public | 40% | 60 months |
| Executive | 10% | 60 months |
| Creator | 5% | 60 months |
| Reserve | 5% | 60 months |

These percentages are **placeholder parameters only**, not a recommendation or an approved allocation. In particular, a shareholder pool does not make token holders shareholders and grants no equity, dividend, voting, or ownership rights.

The creator allocation is released in equal monthly portions over its vesting period. This models gradual accrual rather than an immediate lump sum. All accrual is visible in the monthly ledger.

## Scenarios

- `low`: community release at 0.5x the scheduled rate.
- `base`: community release at 1.0x.
- `high`: community release at 1.5x, capped by its allocated pool.

Other pools are unaffected by the activity scenario. Unreleased community allocation remains unissued; the simulator does not silently redistribute it.

## Run locally

```bash
python research/experiments/tokenomics/hv5_tokenomics_simulator.py --scenario base --months 60
python -m unittest discover -s research/experiments/tokenomics -p 'test_*.py'
```

Outputs: JSON ledger, monthly CSV, and Markdown summary in `tokenomics-v01-results/`.

## Scope and limitations

- Standard-library Python only; no paid services or dependencies.
- No blockchain interaction, private keys, wallets, token minting, transfers, or real money.
- No token price, liquidity, market demand, yield, or guaranteed profit model.
- No legal classification. Any real-world token with profit, equity, dividend, or investment-like rights requires specialist legal and tax review before launch.
- The model currently treats allocation and vesting as transparent accounting rules; it does not determine whether these rules are commercially or legally appropriate.
