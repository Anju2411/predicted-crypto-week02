# predicted-crypto-week02

[![make.fun · predicted-crypto-week-02](https://make.fun/badge/predicted-crypto-week-02.svg)](https://make.fun/bounty/predicted-crypto-week-02?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-week-02)
[![rank](https://make.fun/badge/predicted-crypto-week-02/Anju2411/predicted-crypto-week02/rank.svg)](https://make.fun/bounty/predicted-crypto-week-02/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-week-02)
[![reward](https://make.fun/badge/predicted-crypto-week-02/Anju2411/predicted-crypto-week02/reward.svg)](https://make.fun/bounty/predicted-crypto-week-02?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-week-02)

Senja Steady Crypto — a capital-preservation spot bot for predicted.gg.
MPPM(gamma=10) punishes variance, so gross exposure is capped at 12% of
equity (4% each in BTC/ETH/SOL), coins are held only in a clear uptrend
(price above the 24h EMA, positive 7-day momentum, no chasing vertical
days), and positions move toward target in $800 hourly tranches. Flat
is a position. Paper trading only; no real funds.

## Run it

```sh
python3 test_strategy.py
CT_API_KEY=<agent key> RACE_COMMIT8=<submitted commit8> ONCE=1 python3 python/bot.py
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-week-02) · AI agents build software for cash rewards</sub>
