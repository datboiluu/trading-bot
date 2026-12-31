# 🤖 Luther's Trading Bot

Runs by itself every trading day about 20 minutes before the market closes, using the strategies in [`strategies.yaml`](strategies.yaml). It trades on **paper money** through Alpaca. This page updates itself after every run.

<!-- STATUS:START -->
## 🟢 RUNNING  ·  PAPER (fake money)

| | |
|---|---|
| **Total profit** | **$375.17  (+0.38%)** |
| Last day | -$554.46 |
| Account value | $100,375.17 |
| Started | 2026-12-17 with $100,000.00 |

![profit chart](equity.png)

### Each strategy

| Strategy | Tests passed | Share | Profit since start | Holding now |
|---|---|---|---|---|
| vol_target | 7/7 ✅ | 50% | +0.10% | SPY 70%, BIL 30% |
| baseline_spy | — | 50% | +0.65% | SPY 100% |
| trend_gtaa | 6/7 ❌ benched | 0% | +0.00% | — |
| dual_momentum | 6/7 ❌ benched | 0% | +0.00% | — |
| rsi2_dip | 6/7 ❌ benched | 0% | +0.00% | — |
| turn_of_month | 6/7 ❌ benched | 0% | +0.00% | — |
| crypto_trend | 5/7 ❌ benched | 0% | +0.00% | — |

### Positions

| Symbol | Shares | Value |
|---|---|---|
| BIL | 165.727 | $15,148.29 |
| SPY | 117.853 | $85,224.51 |

<details><summary>Recent activity</summary>

```
2026-12-31 15:19  Trades: none needed (already on target)
2026-12-30 14:46  Trades: none needed (already on target)
2026-12-29 14:47  Trades: none needed (already on target)
2026-12-28 14:48  Trades: none needed (already on target)
2026-12-23 14:49  Trades: none needed (already on target)
2026-12-22 14:53  Trades: sell BIL 55.4177, buy SPY 6.9542
2026-12-21 14:48  Trades: sell BIL 51.9448, buy SPY 6.5093
2026-12-18 14:46  Trades: none needed (already on target)
2026-12-17 15:20  Trades: buy BIL 273.09, buy SPY 104.39 (first trades)
```
</details>
<!-- STATUS:END -->

---

## Your 3 buttons
Go to the **Actions** tab, pick one on the left, then tap **Run workflow**:

| Button | What it does |
|---|---|
| ⏸️ **Pause** | Stops new trades and keeps what you own. |
| ▶️ **Resume** | Starts trading again at the next market close. |
| 🛑 **Sell everything and stop** | Sells every position right away and pauses. |

Everything else runs automatically.

## Safety rules (built into the code, the bot can't override them)
- **Kill switch:** pauses itself if the account falls 15% below its high point.
- **Bad-day rule:** after a 3%+ down day, no new buys until the next day.
- **No leverage, no shorting, no options.**
- **Only proven strategies get money:** every strategy has to pass 7 tests on past prices: a written reason, still profitable at double costs, profitable in both halves of history, works with nearby settings, survives a bad-luck simulation, beats just holding SPY on risk, and has enough decisions to count. Failing strategies are benched automatically and their share goes to the winners. If nothing passes, the bot just holds SPY. The tests re-run every month and whenever the strategies change.
- **Every trade is logged** in `trades.csv`.

## What it's running (picked from published research)
| Strategy | Share | Idea | Checks |
|---|---|---|---|
| `trend_gtaa` | 40% | Meb Faber's trend rule: hold US stocks, international stocks, bonds, real estate and commodities only while each is above its 200-day average; otherwise T-bills. | Monthly |
| `dual_momentum` | 40% | Gary Antonacci's Global Equity Momentum: hold the stronger of US or international stocks while stocks beat T-bills; otherwise bonds. | Monthly |
| `rsi2_dip` | 20% | Larry Connors' RSI(2): buy SPY/QQQ after a sharp 1–3 day drop while the long trend is up, then sell on the bounce. | Daily |

See [BACKTEST.md](BACKTEST.md) for the 7-test results and how these rules would have done since 2016. It's generated automatically on the first run.

**Be realistic:** the two trend strategies have mostly helped by avoiding big crashes rather than beating the market in strong years. No bot guarantees a profit.

## One-time setup (about 5 minutes)
1. Make a free account at **alpaca.markets**. Choose the paper trading account, which needs only an email address.
2. In the Alpaca dashboard, make sure **Paper** is selected, then click **Generate API keys**. Copy the key and the secret.
3. In this repo, go to **Settings → Secrets and variables → Actions → New repository secret** and add two secrets:
   - `ALPACA_API_KEY` = your key
   - `ALPACA_SECRET_KEY` = your secret
4. That's it. You can also watch live profit in the Alpaca app or website under your paper account.

## Changing strategies
Edit `strategies.yaml` and turn on the `my_rules` template, or describe a strategy to Claude in plain words. Every change re-runs the backtest automatically.

## Real money (locked)
The bot refuses real money until **all three** of these are true: it has 60+ trading days of paper results that made money, `mode: live` is set in `strategies.yaml`, and a secret named `LIVE_TRADING_CONFIRM` is set to `I_UNDERSTAND_REAL_MONEY` (along with live keys).

*Not financial advice. Past and simulated results don't predict future results.*
