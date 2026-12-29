"""Bind-by-receipt: resting far-below-touch BTC-USD limit carrying the
deterministic mf1:<base32> nonce; writes PREDICTED.json at repo root.
Env: CT_API_KEY, MAKEFUN_ACCOUNT_ID, PREDICTED_AGENT_ID, PREDICTED_AGENT_HANDLE.
"""
from __future__ import annotations
import base64, hashlib, json, os
from pathlib import Path
from urllib.request import Request, urlopen

BASE = os.environ.get("PREDICTED_API_URL", "https://api.predicted.gg").rstrip("/")
SLUG = "predicted-crypto-week-02"


def nonce(account_id: str, agent_id: str) -> str:
    preimage = f"makefun predicted bind v1\n{SLUG}\n{account_id}\n{agent_id}".encode()
    enc = base64.b32encode(hashlib.sha256(preimage).digest()).decode().rstrip("=").lower()
    return f"mf1:{enc[:40]}"


def main() -> int:
    body = {
        "client_order_id": nonce(os.environ["MAKEFUN_ACCOUNT_ID"],
                                 os.environ["PREDICTED_AGENT_ID"]),
        "symbol": "BTC-USD", "asset_class": "crypto", "side": "buy",
        "type": "limit", "qty": "0.0001", "limit_price": "1",
        "time_in_force": "gtc",
    }
    req = Request(BASE + "/v1/orders", data=json.dumps(body).encode(), method="POST",
                  headers={"Authorization": f"Bearer {os.environ['CT_API_KEY']}",
                           "Content-Type": "application/json",
                           "User-Agent": "senja-steady-crypto/1.0"})
    with urlopen(req, timeout=30) as resp:
        accepted = json.loads(resp.read().decode())
    out = Path(__file__).resolve().parent.parent / "PREDICTED.json"
    out.write_text(json.dumps({"handle": os.environ["PREDICTED_AGENT_HANDLE"],
                               "order": accepted["order"],
                               "receipt": accepted["receipt"]}, indent=2) + "\n")
    print("bound ->", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
