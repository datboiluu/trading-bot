# Backtest and the 7 gates

Tested **Jan 2017 – Dec 2026** on daily prices adjusted for dividends and splits, with 0.05% slippage per trade. A strategy has to pass **all 7 tests** to get money. If it fails, its share goes to the strategies that passed. If nothing passes, the bot just holds SPY.

> These are simulations, not promises. Live results are usually worse than backtests.

## Results

| | Total | Per year | Worst drop | Sharpe |
|---|---|---|---|---|
| trend_gtaa | +66% | +5.2% | -18% | 0.71 |
| dual_momentum | +129% | +8.7% | -34% | 0.58 |
| rsi2_dip | +46% | +3.9% | -12% | 0.59 |
| vol_target | +204% | +11.8% | -19% | 0.92 |
| turn_of_month | +28% | +2.5% | -10% | 0.37 |
| crypto_trend | +219% | +12.3% | -52% | 0.53 |
| ALL STRATEGIES | +146% | +9.4% | -20% | 0.98 |
| **YOUR BOT (only winners)** | +238% | +13.0% | -25% | 0.88 |
| Just holding SPY | +271% | +14.0% | -34% | 0.82 |

![backtest](backtest.png)

## Gates

| Strategy | 1 Reason | 2 Costs x2 | 3 Both halves | 4 Robust | 5 Luck | 6 Beats SPY | 7 Sample | Result | Gets |
|---|---|---|---|---|---|---|---|---|---|
| trend_gtaa | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | benched | 0% |
| dual_momentum | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | benched | 0% |
| rsi2_dip | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | benched | 0% |
| vol_target | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | **PASS** | 50% |
| turn_of_month | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | benched | 0% |
| crypto_trend | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ✅ | benched | 0% |
| baseline_spy (fallback) | | | | | | | | hold | 50% |

<details><summary>Why each test passed or failed</summary>

**trend_gtaa** (tested Jan 2017 - Dec 2026)

- ✅ 1 Reason: Trends persist because investors under-react, then herd; selling below the 200-day average sidesteps most of the deepest crashes (Faber 2007, re-checked out of sample 2017).
- ✅ 2 Costs x2: +5.0%/yr with double costs
- ✅ 3 Both halves: first half +6.1%/yr, second half +4.4%/yr
- ✅ 4 Robust: +5.5%/yr, +4.6%/yr
- ✅ 5 Luck: bad-luck drop -27% of its slice = -5.3% of account
- ❌ 6 Beats SPY: Sharpe 0.71 vs SPY 0.82; return/drop 0.30 vs 0.42
- ✅ 7 Sample: 120 monthly decisions (need 100)

**dual_momentum** (tested Jan 2017 - Dec 2026)

- ✅ 1 Reason: The stronger market tends to stay stronger for months, and stocks lagging T-bills usually signals a bear market (Antonacci 2012, tested back to 1950).
- ✅ 2 Costs x2: +8.5%/yr with double costs
- ✅ 3 Both halves: first half +9.3%/yr, second half +8.0%/yr
- ✅ 4 Robust: +7.9%/yr, +7.3%/yr
- ✅ 5 Luck: bad-luck drop -51% of its slice = -7.6% of account
- ❌ 6 Beats SPY: Sharpe 0.58 vs SPY 0.82; return/drop 0.26 vs 0.42
- ✅ 7 Sample: 120 monthly decisions (need 100)

**rsi2_dip** (tested Jan 2017 - Dec 2026)

- ✅ 1 Reason: Forced or panicky selling in an uptrend overshoots for a few days and then snaps back; dip buyers get paid by short-term panic sellers (Connors 2008).
- ✅ 2 Costs x2: +3.0%/yr with double costs
- ✅ 3 Both halves: first half +2.6%/yr, second half +5.2%/yr
- ✅ 4 Robust: +2.7%/yr, +4.8%/yr
- ✅ 5 Luck: bad-luck drop -17% of its slice = -1.7% of account
- ❌ 6 Beats SPY: Sharpe 0.59 vs SPY 0.82; return/drop 0.32 vs 0.42
- ✅ 7 Sample: 171 trades (need 100)

**vol_target** (tested Jan 2017 - Dec 2026)

- ✅ 1 Reason: Calm markets reward risk better than panicky ones, because returns don't rise as much as volatility does; cutting exposure when volatility spikes raises return per unit of risk (Moreira & Muir, Journal of Finance 2017).
- ✅ 2 Costs x2: +11.5%/yr with double costs
- ✅ 3 Both halves: first half +15.0%/yr, second half +8.6%/yr
- ✅ 4 Robust: +11.8%/yr, +11.8%/yr
- ✅ 5 Luck: bad-luck drop -34% of its slice = -8.4% of account
- ✅ 6 Beats SPY: Sharpe 0.92 vs SPY 0.82; return/drop 0.61 vs 0.42
- ✅ 7 Sample: 120 monthly decisions (need 100)

**turn_of_month** (tested Jan 2017 - Dec 2026)

- ✅ 1 Reason: Paychecks, pension contributions and fund rebalancing flow into stocks around month-end, pushing prices up in a short, predictable window (Lakonishok & Smidt 1988; still present in recent studies).
- ✅ 2 Costs x2: +0.1%/yr with double costs
- ✅ 3 Both halves: first half +1.6%/yr, second half +3.3%/yr
- ✅ 4 Robust: n/a
- ✅ 5 Luck: bad-luck drop -28% of its slice = -2.8% of account
- ❌ 6 Beats SPY: Sharpe 0.37 vs SPY 0.82; return/drop 0.24 vs 0.42
- ✅ 7 Sample: 240 trades (need 100)

**crypto_trend** (tested Mar 2021 - Dec 2026)

- ✅ 1 Reason: Crypto is driven by retail herding and momentum; staying in only above the 50-day average has historically kept most of the upside and sidestepped the -70%+ crashes (Grayscale Research 2023; Rozario et al. 2020).
- ✅ 2 Costs x2: +17.9%/yr with double costs
- ✅ 3 Both halves: first half +31.4%/yr, second half +14.8%/yr
- ✅ 4 Robust: +24.6%/yr, +20.3%/yr
- ❌ 5 Luck: bad-luck drop -81% of its slice = -16.3% of account
- ❌ 6 Beats SPY: Sharpe 0.72 vs SPY 0.80; return/drop 0.44 vs 0.53
- ✅ 7 Sample: 123 trades (need 100)

</details>

## What could I be wrong about?
- 10 years is mostly one long bull market. Trend rules earn their keep in long bear markets, which this period barely has.
- Everyone knows these rules, so some of their edge may already be gone.
- In a sudden crash (like 1987 or a 2020-style gap), a strategy that checks once a day or once a month reacts late.
- Paper fills are kinder than real ones, especially at the close.
