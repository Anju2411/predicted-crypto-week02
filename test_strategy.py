import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "python"))
from strategy import drawdown_scale, plan_trades, target_usd, trend_ok

def rising(n=200, start=100.0, step=0.1):
    return [start + i * step for i in range(n)]

def test_trend_gate():
    assert trend_ok(rising())
    assert not trend_ok(list(reversed(rising())))
    assert not trend_ok([100.0] * 200)
    assert not trend_ok([100.0] * 10)

def test_targets_capped():
    assert target_usd(100_000, True) == 4_000
    assert target_usd(100_000, False) == 0
    assert target_usd(100_000, True, scale=0.5) == 2_000

def test_tranches_and_deadband():
    trades = plan_trades(100_000, {}, {"BTC-USD": True, "ETH-USD": False, "SOL-USD": True})
    assert {t["symbol"] for t in trades} == {"BTC-USD", "SOL-USD"}
    assert all(t["notional"] == 800 for t in trades)
    assert plan_trades(100_000, {"BTC-USD": 3_900}, {"BTC-USD": True}) == []

def test_sell_never_exceeds_holdings():
    trades = plan_trades(100_000, {"BTC-USD": 500}, {"BTC-USD": False})
    assert trades and trades[0]["side"] == "sell" and trades[0]["notional"] == 500

if __name__ == "__main__":
    test_trend_gate(); test_targets_capped()
    test_tranches_and_deadband(); test_sell_never_exceeds_holdings()
    assert drawdown_scale(100_000, 100_000) == 1.0
    assert drawdown_scale(98_500, 100_000) == 0.5
    assert drawdown_scale(97_000, 100_000) == 0.25
    print("all strategy tests pass")
