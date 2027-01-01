"""Deterministic-seed stochastic market stress model; research only."""
from dataclasses import dataclass
import math
import random

@dataclass(frozen=True)
class Result:
    sold: float
    backlog: float
    proceeds: float
    ending_price: float
    buyer_cash: float
    periods_to_clear: int | None

def simulate(waves, base_demand, depth, *, seed=1, volatility=.25,
             response_lag=1, buyer_cash=10000.0, monthly_budget=1000.0,
             elasticity=1.0, periods=36, initial_price=1.0, impact=.1):
    if (base_demand < 0 or depth <= 0 or volatility < 0 or response_lag < 0
        or buyer_cash < 0 or monthly_budget < 0 or elasticity < 0
        or periods < 1 or initial_price <= 0 or impact < 0):
        raise ValueError("invalid parameters")
    if any(x < 0 for x in waves):
        raise ValueError("negative sell wave")
    rng = random.Random(seed)
    pending = [0.0] * (response_lag + 1)
    backlog = sold = proceeds = 0.0
    cash = buyer_cash
    price = initial_price
    clear_at = None
    for month in range(1, periods + 1):
        backlog += waves[month-1] if month <= len(waves) else 0.0
        shock = rng.lognormvariate(-.5*volatility**2, volatility) if volatility else 1.0
        pending.append(base_demand * shock)
        arrived = pending.pop(0)
        # A lower price attracts more quantity, but buyers cannot spend beyond cash.
        desired = arrived * (price / initial_price) ** (-elasticity)
        affordable = cash / price if price else 0.0
        fill = min(backlog, desired, affordable)
        if fill:
            if impact:
                cash_received = initial_price * depth / impact * (
                    math.exp(-impact*sold/depth) -
                    math.exp(-impact*(sold+fill)/depth))
            else:
                cash_received = price * fill
            # Spending is at the current marginal price; sellers receive modeled proceeds.
            spend = price * fill
            cash -= spend
            proceeds += cash_received
            sold += fill
            backlog -= fill
            price = initial_price * math.exp(-impact*sold/depth)
        cash += monthly_budget
        if backlog <= 1e-9 and month >= len(waves) and clear_at is None:
            clear_at = month
    return Result(sold, backlog, proceeds, price, cash, clear_at)

def repeated_waves(total=10000, periods=24, concentration=.5,
                   shock_fraction=.5, shock_every=6):
    if total < 0 or periods < 1 or not 0 <= concentration <= 1 or not 0 <= shock_fraction <= 1 or shock_every < 1:
        raise ValueError("invalid scenario")
    waves = [total*(1-concentration)/periods for _ in range(periods)]
    whale = total*concentration
    for i in range(shock_every-1, periods, shock_every):
        waves[i] += whale*shock_fraction
    return waves
