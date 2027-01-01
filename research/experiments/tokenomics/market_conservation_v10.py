"""Cash-conserving stochastic market stress model; research only."""
from dataclasses import dataclass
import math
import random

@dataclass(frozen=True)
class Result:
    sold: float
    backlog: float
    proceeds: float
    buyer_spend: float
    ending_price: float
    buyer_cash: float
    total_offered: float
    periods_to_clear: int | None

def _curve_cost(sold, fill, depth, initial_price, impact):
    if fill <= 0:
        return 0.0
    if impact == 0:
        return initial_price * fill
    return initial_price * depth / impact * (
        math.exp(-impact * sold / depth) -
        math.exp(-impact * (sold + fill) / depth))

def _affordable_fill(sold, wanted, cash, depth, initial_price, impact):
    if wanted <= 0 or cash <= 0:
        return 0.0
    if _curve_cost(sold, wanted, depth, initial_price, impact) <= cash:
        return wanted
    if impact == 0:
        return min(wanted, cash / initial_price)
    remaining = math.exp(-impact * sold / depth) - cash * impact / (initial_price * depth)
    if remaining <= 0:
        return wanted
    max_fill = -depth / impact * math.log(remaining) - sold
    return max(0.0, min(wanted, max_fill))

def simulate(waves, base_demand, depth, *, seed=1, volatility=.25,
             response_lag=1, buyer_cash=10000.0, monthly_budget=1000.0,
             elasticity=1.0, periods=36, initial_price=1.0, impact=.1):
    values = (base_demand, depth, volatility, buyer_cash, monthly_budget, elasticity, initial_price, impact)
    if (any(not math.isfinite(x) for x in values) or base_demand < 0 or depth <= 0
        or volatility < 0 or not isinstance(response_lag, int) or isinstance(response_lag, bool) or response_lag < 0
        or buyer_cash < 0 or monthly_budget < 0 or elasticity < 0
        or not isinstance(periods, int) or isinstance(periods, bool) or periods < 1
        or initial_price <= 0 or impact < 0):
        raise ValueError("invalid parameters")
    if any((not math.isfinite(x) or x < 0) for x in waves):
        raise ValueError("invalid sell wave")
    rng = random.Random(seed)
    pending = [0.0] * response_lag
    backlog = sold = proceeds = spend_total = 0.0
    cash = buyer_cash
    price = initial_price
    clear_at = None
    total_offered = sum(waves)
    for month in range(1, periods + 1):
        if month <= len(waves):
            backlog += waves[month - 1]
        shock = rng.lognormvariate(-.5 * volatility**2, volatility) if volatility else 1.0
        pending.append(base_demand * shock)
        arrived = pending.pop(0)
        desired = arrived * (price / initial_price) ** (-elasticity)
        fill = _affordable_fill(sold, min(backlog, desired), cash, depth, initial_price, impact)
        cost = _curve_cost(sold, fill, depth, initial_price, impact)
        if fill:
            cash -= cost
            proceeds += cost
            spend_total += cost
            sold += fill
            backlog -= fill
            price = initial_price * math.exp(-impact * sold / depth)
        cash += monthly_budget
        if backlog <= 1e-9 and month >= len(waves) and clear_at is None:
            clear_at = month
    return Result(sold, max(0.0, backlog), proceeds, spend_total, price,
                  cash, total_offered, clear_at)

def repeated_waves(total=10000, periods=24, concentration=.5,
                   shock_fraction=.5, shock_every=6):
    if (not all(math.isfinite(x) for x in (total, concentration, shock_fraction))
        or total < 0 or periods < 1 or not 0 <= concentration <= 1
        or not 0 <= shock_fraction <= 1 or shock_every < 1):
        raise ValueError("invalid scenario")
    waves = [total * (1 - concentration) / periods for _ in range(periods)]
    whale = total * concentration
    for i in range(shock_every - 1, periods, shock_every):
        waves[i] += whale * shock_fraction
    return waves
