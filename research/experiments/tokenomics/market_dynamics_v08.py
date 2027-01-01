"""Research-only market dynamics; no real token, order or venue."""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class Result:
    sold: float
    backlog: float
    proceeds: float
    last_price: float
    periods_to_clear: int | None

def simulate(waves, base_demand, depth, elasticity=1.0, periods=36,
             initial_price=1.0, impact=0.1):
    if base_demand < 0 or depth <= 0 or elasticity < 0 or periods < 1 or initial_price <= 0 or impact < 0:
        raise ValueError("invalid parameters")
    if any(x < 0 for x in waves):
        raise ValueError("negative sell wave")
    backlog = sold = proceeds = 0.0
    clear_at = None
    price = initial_price
    for month in range(1, periods + 1):
        backlog += waves[month-1] if month <= len(waves) else 0.0
        demand = base_demand * (price / initial_price) ** (-elasticity)
        fill = min(backlog, demand)
        if fill:
            if impact:
                cash = initial_price * depth / impact * (
                    math.exp(-impact*sold/depth) -
                    math.exp(-impact*(sold+fill)/depth))
            else:
                cash = price * fill
            proceeds += cash
            sold += fill
            backlog -= fill
            price = initial_price * math.exp(-impact*sold/depth)
        if backlog <= 1e-9 and month >= len(waves) and clear_at is None:
            clear_at = month
    return Result(sold, backlog, proceeds, price, clear_at)

def make_waves(total=10000, periods=10, concentration=.5, shock_fraction=.5):
    if total < 0 or periods < 1 or not 0 <= concentration <= 1 or not 0 <= shock_fraction <= 1:
        raise ValueError("invalid scenario")
    waves = [total*(1-concentration)/periods for _ in range(periods)]
    waves[periods//2] += total*concentration*shock_fraction
    return waves
