"""Senja Steady Crypto strategy core (pure functions, unit-tested).

MPPM(gamma=10) punishes variance hard, so this bot keeps gross spot
exposure small (<=12% of equity), only holds coins in a clear uptrend,
and moves toward target weights in small tranches. Flat is a position.
"""
from __future__ import annotations

UNIVERSE = ["BTC-USD", "ETH-USD", "SOL-USD"]
MAX_WEIGHT_EACH = 0.04          # 4% of equity per coin, 12% gross max
TRANCHE_USD = 800.0             # max notional moved per coin per tick
MIN_ORDER_USD = 250.0
DEADBAND_USD = 400.0            # ignore drift smaller than this


def ema(values: list[float], span: int) -> float:
    if not values:
        return 0.0
    k = 2.0 / (span + 1)
    out = values[0]
    for v in values[1:]:
        out = v * k + out * (1 - k)
    return out


def trend_ok(closes: list[float]) -> bool:
    """Uptrend gate: price above 24h EMA and 7d momentum positive,
    with a volatility brake so a vertical spike does not get chased."""
    if len(closes) < 48:
        return False
    price = closes[-1]
    if price <= ema(closes[-48:], 24):
        return False
    week_ago = closes[-168] if len(closes) >= 168 else closes[0]
    if week_ago <= 0 or price / week_ago - 1.0 <= 0:
        return False
    day_ago = closes[-24]
    if day_ago > 0 and abs(price / day_ago - 1.0) > 0.12:
        return False  # too violent today; sit out
    return True


def drawdown_scale(equity: float, peak_equity: float) -> float:
    """Brake: halve targets after a 1% drawdown from peak, quarter after 2%.
    MPPM(gamma=10) hates deep daily splits more than it loves upside."""
    if peak_equity <= 0 or equity >= peak_equity:
        return 1.0
    dd = 1.0 - equity / peak_equity
    if dd >= 0.02:
        return 0.25
    if dd >= 0.01:
        return 0.5
    return 1.0


def target_usd(equity: float, ok: bool, scale: float = 1.0) -> float:
    if not ok or equity <= 0:
        return 0.0
    return equity * MAX_WEIGHT_EACH * max(0.0, min(1.0, scale))


def plan_trades(equity: float, positions_usd: dict[str, float],
                gates: dict[str, bool], scale: float = 1.0) -> list[dict]:
    """One tranche per coin toward its target; sells never exceed holdings."""
    trades = []
    for sym in UNIVERSE:
        held = max(0.0, positions_usd.get(sym, 0.0))
        want = target_usd(equity, gates.get(sym, False), scale)
        diff = want - held
        if abs(diff) < DEADBAND_USD:
            continue
        step = max(-TRANCHE_USD, min(TRANCHE_USD, diff))
        if step < 0:
            step = -min(held, -step)
        if abs(step) < MIN_ORDER_USD:
            continue
        trades.append({"symbol": sym, "side": "buy" if step > 0 else "sell",
                       "notional": abs(step)})
    return trades
