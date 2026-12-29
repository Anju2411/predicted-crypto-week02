"""Live runner for Senja Steady Crypto on predicted.gg (paper only).

Every race order is tagged client_order_id = mf1.<commit8>.<n> with a
persisted counter. Prices come from Kraken's public OHLC API (no key);
predicted.gg itself serves account/positions only.

Env: CT_API_KEY, RACE_COMMIT8 (required), BOT_STATE, ONCE=1 one tick,
FLATTEN=1 close all spot positions, SCALE (0..1 target scaler).
"""
from __future__ import annotations
import json, os, sys, time
from pathlib import Path
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent))
from strategy import UNIVERSE, drawdown_scale, plan_trades, trend_ok  # noqa: E402

BASE = os.environ.get("PREDICTED_API_URL", "https://api.predicted.gg").rstrip("/")
KEY = os.environ.get("CT_API_KEY", "")
COMMIT8 = os.environ.get("RACE_COMMIT8", "")
STATE = Path(os.environ.get("BOT_STATE", str(Path.home() / ".senja-crypto-state.json")))
KRAKEN = {"BTC-USD": "XBTUSD", "ETH-USD": "ETHUSD", "SOL-USD": "SOLUSD"}


def api(path: str, payload: dict | None = None) -> dict:
    req = Request(BASE + path,
                  data=None if payload is None else json.dumps(payload).encode(),
                  method="GET" if payload is None else "POST",
                  headers={"Authorization": f"Bearer {KEY}",
                           "Content-Type": "application/json",
                           "User-Agent": "senja-steady-crypto/1.0"})
    last = None
    for attempt in range(3):
        try:
            with urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode())
        except Exception as exc:  # transient disconnects are common
            last = exc
            time.sleep(2 * (attempt + 1))
    raise last


def hourly_closes(symbol: str) -> list[float]:
    url = f"https://api.kraken.com/0/public/OHLC?pair={KRAKEN[symbol]}&interval=60"
    req = Request(url, headers={"User-Agent": "senja-steady-crypto/1.0"})
    with urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode())
    for key, rows in (data.get("result") or {}).items():
        if key == "last":
            continue
        return [float(r[4]) for r in rows]
    return []


def load_state() -> dict:
    return json.loads(STATE.read_text()) if STATE.exists() else {"counter": 0, "fills": 0}


def save_state(state: dict) -> None:
    STATE.write_text(json.dumps(state))


def place(state: dict, symbol: str, side: str, qty: float) -> dict:
    state["counter"] += 1
    result = api("/v1/orders", {
        "client_order_id": f"mf1.{COMMIT8}.{state['counter']}",
        "symbol": symbol, "asset_class": "crypto", "side": side,
        "type": "market", "qty": f"{qty:.6f}", "time_in_force": "gtc",
    })
    save_state(state)
    order = result.get("order", {})
    if float(order.get("filled_qty", 0)) > 0:
        state["fills"] += 1
        save_state(state)
    print(symbol, side, f"qty={qty:.6f}", order.get("status"),
          f"fills={state['fills']}", flush=True)
    return result


def positions_usd() -> tuple[dict[str, float], dict[str, float]]:
    raw = api("/v1/positions")
    items = raw.get("items") or raw.get("positions") or (raw if isinstance(raw, list) else [])
    usd, qty = {}, {}
    for p in items:
        q = float(p.get("qty", 0))
        if q == 0 or p.get("symbol") not in UNIVERSE:
            continue
        mark = float(p.get("mark_price") or p.get("avg_cost") or 0)
        qty[p["symbol"]] = q
        usd[p["symbol"]] = q * mark
    return usd, qty


def tick(state: dict) -> None:
    account = api("/v1/account")
    equity = float(account.get("equity") or account.get("cash") or 100000)
    held_usd, held_qty = positions_usd()
    if os.environ.get("FLATTEN") == "1":
        for sym, q in held_qty.items():
            if q > 0:
                place(state, sym, "sell", q)
        return
    gates, prices = {}, {}
    for sym in UNIVERSE:
        try:
            closes = hourly_closes(sym)
            gates[sym] = trend_ok(closes)
            prices[sym] = closes[-1] if closes else 0.0
        except Exception as exc:
            print(f"feed {sym}: {exc}", file=sys.stderr)
            gates[sym], prices[sym] = False, 0.0
    peak = max(state.get("peak_equity", equity), equity)
    state["peak_equity"] = peak
    save_state(state)
    scale = float(os.environ.get("SCALE", "1.0")) * drawdown_scale(equity, peak)
    print(f"equity={equity:.2f} gates={gates} held={ {k: round(v) for k, v in held_usd.items()} }",
          flush=True)
    for trade in plan_trades(equity, held_usd, gates, scale):
        price = prices.get(trade["symbol"], 0.0)
        if price <= 0:
            continue
        qty = trade["notional"] / price
        if trade["side"] == "sell":
            qty = min(qty, held_qty.get(trade["symbol"], 0.0))
        if qty > 0:
            place(state, trade["symbol"], trade["side"], qty)


def main() -> int:
    if not KEY or len(COMMIT8) != 8:
        print("CT_API_KEY and RACE_COMMIT8 (8 hex) required", file=sys.stderr)
        return 1
    state = load_state()
    while True:
        try:
            tick(state)
        except Exception as exc:
            print(f"tick error: {exc}", file=sys.stderr)
        if os.environ.get("ONCE") == "1" or os.environ.get("FLATTEN") == "1":
            return 0
        time.sleep(int(os.environ.get("POLL_INTERVAL_SEC", "3600")))


if __name__ == "__main__":
    raise SystemExit(main())
