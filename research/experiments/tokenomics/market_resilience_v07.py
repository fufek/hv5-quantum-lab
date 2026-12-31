"""Research-only order-book stress model. No real assets or orders."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Result:
    sold: float
    unsold: float
    proceeds: float
    last_price: float | None

def simulate(waves, initial_bids, demand_per_wave, initial_price=1.0, depth=1000.0, impact=0.1):
    """Finite initial bids plus exogenous replenishment; price falls with sold depth.
    depth is a reference quantity, not additional hidden liquidity.
    """
    if min(initial_bids, demand_per_wave, initial_price, depth, impact) < 0 or depth == 0:
        raise ValueError("invalid parameters")
    bids, sold, unsold, proceeds = initial_bids, 0., 0., 0.
    last = None
    for offered in waves:
        if offered < 0:
            raise ValueError("negative offer")
        bids += demand_per_wave
        fill = min(offered, bids)
        # Integrate exponential marginal price over the filled quantity.
        import math
        if fill:
            if impact:
                cash = initial_price * depth / impact * (math.exp(-impact*sold/depth)-math.exp(-impact*(sold+fill)/depth))
            else:
                cash = initial_price * fill
            proceeds += cash
            sold += fill
            last = initial_price * math.exp(-impact*sold/depth)
        bids -= fill
        unsold += offered-fill
    return Result(sold, unsold, proceeds, last)

def sell_waves(total, periods, concentration, shock_period=None, shock_fraction=0.0):
    """concentration is top-holder fraction; shock is a fraction of that holding."""
    if not 0 <= concentration <= 1 or not 0 <= shock_fraction <= 1 or periods < 1:
        raise ValueError("invalid scenario")
    waves = [total*(1-concentration)/periods]*periods
    if shock_period is not None:
        waves[shock_period] += total*concentration*shock_fraction
    return waves

if __name__ == "__main__":
    for demand in (0, 100, 500, 1000):
        for concentration in (.1,.5,.9):
            waves = sell_waves(10000, 10, concentration, 4, .5)
            print(demand, concentration, simulate(waves, 0, demand))
