# Tokenomics experiment v0.2

This branch contains a **research-only accounting simulator**. It is not a real token, smart contract, wallet, exchange listing, payment, or offer of financial rights.

## Experimental allocation defaults

| Pool | Share of maximum supply | Linear vesting |
|---|---:|---:|
| Employees | 20% | 48 months |
| Shareholders | 20% | 60 months |
| Community / public | 40% | 60 months |
| Executive | 10% | 60 months |
| Creator | 5% | 60 months |
| Reserve | 5% | 60 months |

All percentages and periods are placeholders for testing, not approved economics. A shareholder token pool does not make token holders shareholders and grants no equity, dividend, voting, or ownership rights.

## Two separate creator mechanisms

1. **Creator token allocation:** a 5% pool in the example, released linearly over 60 months. These units are not cash, revenue, or profit.
2. **Modeled creator profit-share:** a separate configurable percentage of positive modeled net profit (monthly revenue minus operating costs). It defaults to 0%, is capped optionally, and is recorded in abstract simulation units only. Loss-making months produce no accrual. It does not create an actual payment or legal entitlement.

Never combine these two columns as if they were the same asset or benefit.

## Community activity scenarios

- `low`: community release at 0.5x the scheduled rate.
- `base`: community release at 1.0x.
- `high`: community release at 1.5x, capped by its allocated pool.

High activity accelerates community vesting; it does not increase the maximum community allocation. Unreleased community allocation remains unissued and is not silently redistributed.

## Run locally

```bash
python research/experiments/tokenomics/hv5_tokenomics_simulator.py --scenario base --months 60
python research/experiments/tokenomics/hv5_tokenomics_simulator.py --scenario base --months 60 --monthly-revenue 10000 --monthly-operating-costs 8000 --creator-profit-share-percent 5 --creator-profit-share-cap 5000
python -m unittest discover -s research/experiments/tokenomics -p 'test_*.py'
```

The example revenue/cost values are arbitrary units for demonstrating the arithmetic, not forecasts or currency. Outputs include JSON, monthly CSV, and Markdown summary.

## Checks and limitations

- Standard-library Python only; no paid services or dependencies.
- Validates finite inputs, percentage totals, role names, and positive integer vesting periods.
- No blockchain interaction, private keys, wallets, token minting, transfers, or real money.
- No token price, liquidity, market demand, yield, or guaranteed profit model.
- No legal classification. Any real-world token with profit, equity, dividend, or investment-like rights requires specialist legal and tax review before launch.
- The model does not determine whether allocations, employment compensation, securities, shareholder rights, or profit-share arrangements are commercially or legally appropriate.
