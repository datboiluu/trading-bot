# Backtest and the 7 gates

Tested **Jan 2017 – Dec 2026** on daily prices adjusted for dividends and splits, with 0.05% slippage per trade. A strategy has to pass **all 7 tests** to get money. If it fails, its share goes to the strategies that passed. If nothing passes, the bot just holds SPY.

> These are simulations, not promises. Live results are usually worse than backtests.

## Results

| | Total | Per year | Worst drop | Sharpe |
|---|---|---|---|---|
| trend_gtaa | +64% | +5.1% | -18% | 0.69 |
| dual_momentum | +122% | +8.4% | -34% | 0.57 |
| rsi2_dip | +46% | +3.9% | -12% | 0.59 |
| ALL STRATEGIES | +85% | +6.4% | -22% | 0.68 |
| **YOUR BOT (only winners)** | +252% | +13.5% | -34% | 0.80 |
| Just holding SPY | +252% | +13.5% | -34% | 0.80 |

![backtest](backtest.png)

## Gates

| Strategy | 1 Reason | 2 Costs x2 | 3 Both halves | 4 Robust | 5 Luck | 6 Beats SPY | 7 Sample | Result | Gets |
|---|---|---|---|---|---|---|---|---|---|
| trend_gtaa | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | benched | 0% |
| dual_momentum | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ✅ | benched | 0% |
| rsi2_dip | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | benched | 0% |
| baseline_spy (fallback) | | | | | | | | hold | 100% |

<details><summary>Why each test passed or failed</summary>

**trend_gtaa**

- ✅ 1 Reason: Trends persist because investors under-react, then herd; selling below the 200-day average sidesteps most of the deepest crashes (Faber 2007, re-checked out of sample 2017).
- ✅ 2 Costs x2: +4.9%/yr with double costs
- ✅ 3 Both halves: first half +6.0%/yr, second half +4.1%/yr
- ✅ 4 Robust: +5.5%/yr, +4.4%/yr
- ✅ 5 Luck: bad-luck drop -26% of its slice = -10.4% of account
- ❌ 6 Beats SPY: Sharpe 0.69 vs SPY 0.80; return/drop 0.29 vs 0.40
- ✅ 7 Sample: 120 monthly decisions (need 100)

**dual_momentum**

- ✅ 1 Reason: The stronger market tends to stay stronger for months, and stocks lagging T-bills usually signals a bear market (Antonacci 2012, tested back to 1950).
- ✅ 2 Costs x2: +8.2%/yr with double costs
- ✅ 3 Both halves: first half +9.1%/yr, second half +7.4%/yr
- ✅ 4 Robust: +7.3%/yr, +7.0%/yr
- ❌ 5 Luck: bad-luck drop -52% of its slice = -20.8% of account
- ❌ 6 Beats SPY: Sharpe 0.57 vs SPY 0.80; return/drop 0.25 vs 0.40
- ✅ 7 Sample: 120 monthly decisions (need 100)

**rsi2_dip**

- ✅ 1 Reason: Forced or panicky selling in an uptrend overshoots for a few days and then snaps back; dip buyers get paid by short-term panic sellers (Connors 2008).
- ✅ 2 Costs x2: +3.0%/yr with double costs
- ✅ 3 Both halves: first half +2.7%/yr, second half +5.2%/yr
- ✅ 4 Robust: +2.7%/yr, +4.8%/yr
- ✅ 5 Luck: bad-luck drop -18% of its slice = -3.7% of account
- ❌ 6 Beats SPY: Sharpe 0.59 vs SPY 0.80; return/drop 0.32 vs 0.40
- ✅ 7 Sample: 171 trades (need 100)

</details>

## What could I be wrong about?
- 10 years is mostly one long bull market. Trend rules earn their keep in long bear markets, which this period barely has.
- Everyone knows these rules, so some of their edge may already be gone.
- In a sudden crash (like 1987 or a 2020-style gap), a strategy that checks once a day or once a month reacts late.
- Paper fills are kinder than real ones, especially at the close.
