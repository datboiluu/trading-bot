# Backtest and the 7 gates

Tested **Jan 2017 – Dec 2026** on daily prices adjusted for dividends and splits, with 0.05% slippage per trade. A strategy has to pass **all 7 tests** to get money. If it fails, its share goes to the strategies that passed. If nothing passes, the bot just holds SPY.

> These are simulations, not promises. Live results are usually worse than backtests.

## Results

| | Total | Per year | Worst drop | Sharpe |
|---|---|---|---|---|
| trend_gtaa | +64% | +5.1% | -18% | 0.69 |
| dual_momentum | +122% | +8.4% | -34% | 0.57 |
| rsi2_dip | +46% | +3.9% | -12% | 0.59 |
| vol_target | +197% | +11.6% | -19% | 0.91 |
| turn_of_month | +29% | +2.6% | -10% | 0.38 |
| crypto_trend | +219% | +12.4% | -52% | 0.53 |
| ALL STRATEGIES | +142% | +9.3% | -20% | 0.97 |
| **YOUR BOT (only winners)** | +225% | +12.6% | -25% | 0.86 |
| Just holding SPY | +252% | +13.5% | -34% | 0.80 |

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
- ✅ 2 Costs x2: +4.9%/yr with double costs
- ✅ 3 Both halves: first half +6.0%/yr, second half +4.1%/yr
- ✅ 4 Robust: +5.5%/yr, +4.4%/yr
- ✅ 5 Luck: bad-luck drop -26% of its slice = -5.2% of account
- ❌ 6 Beats SPY: Sharpe 0.69 vs SPY 0.80; return/drop 0.29 vs 0.40
- ✅ 7 Sample: 120 monthly decisions (need 100)

**dual_momentum** (tested Jan 2017 - Dec 2026)

- ✅ 1 Reason: The stronger market tends to stay stronger for months, and stocks lagging T-bills usually signals a bear market (Antonacci 2012, tested back to 1950).
- ✅ 2 Costs x2: +8.2%/yr with double costs
- ✅ 3 Both halves: first half +9.1%/yr, second half +7.4%/yr
- ✅ 4 Robust: +7.3%/yr, +7.0%/yr
- ✅ 5 Luck: bad-luck drop -52% of its slice = -7.8% of account
- ❌ 6 Beats SPY: Sharpe 0.57 vs SPY 0.80; return/drop 0.25 vs 0.40
- ✅ 7 Sample: 120 monthly decisions (need 100)

**rsi2_dip** (tested Jan 2017 - Dec 2026)

- ✅ 1 Reason: Forced or panicky selling in an uptrend overshoots for a few days and then snaps back; dip buyers get paid by short-term panic sellers (Connors 2008).
- ✅ 2 Costs x2: +3.0%/yr with double costs
- ✅ 3 Both halves: first half +2.7%/yr, second half +5.2%/yr
- ✅ 4 Robust: +2.7%/yr, +4.8%/yr
- ✅ 5 Luck: bad-luck drop -18% of its slice = -1.8% of account
- ❌ 6 Beats SPY: Sharpe 0.59 vs SPY 0.80; return/drop 0.32 vs 0.40
- ✅ 7 Sample: 171 trades (need 100)

**vol_target** (tested Jan 2017 - Dec 2026)

- ✅ 1 Reason: Calm markets reward risk better than panicky ones, because returns don't rise as much as volatility does; cutting exposure when volatility spikes raises return per unit of risk (Moreira & Muir, Journal of Finance 2017).
- ✅ 2 Costs x2: +11.3%/yr with double costs
- ✅ 3 Both halves: first half +14.9%/yr, second half +8.2%/yr
- ✅ 4 Robust: +11.5%/yr, +11.5%/yr
- ✅ 5 Luck: bad-luck drop -35% of its slice = -8.7% of account
- ✅ 6 Beats SPY: Sharpe 0.91 vs SPY 0.80; return/drop 0.60 vs 0.40
- ✅ 7 Sample: 120 monthly decisions (need 100)

**turn_of_month** (tested Jan 2017 - Dec 2026)

- ✅ 1 Reason: Paychecks, pension contributions and fund rebalancing flow into stocks around month-end, pushing prices up in a short, predictable window (Lakonishok & Smidt 1988; still present in recent studies).
- ✅ 2 Costs x2: +0.2%/yr with double costs
- ✅ 3 Both halves: first half +1.6%/yr, second half +3.6%/yr
- ✅ 4 Robust: n/a
- ✅ 5 Luck: bad-luck drop -29% of its slice = -2.9% of account
- ❌ 6 Beats SPY: Sharpe 0.38 vs SPY 0.80; return/drop 0.25 vs 0.40
- ✅ 7 Sample: 239 trades (need 100)

**crypto_trend** (tested Mar 2021 - Dec 2026)

- ✅ 1 Reason: Crypto is driven by retail herding and momentum; staying in only above the 50-day average has historically kept most of the upside and sidestepped the -70%+ crashes (Grayscale Research 2023; Rozario et al. 2020).
- ✅ 2 Costs x2: +18.0%/yr with double costs
- ✅ 3 Both halves: first half +30.1%/yr, second half +16.3%/yr
- ✅ 4 Robust: +24.8%/yr, +20.4%/yr
- ❌ 5 Luck: bad-luck drop -81% of its slice = -16.2% of account
- ❌ 6 Beats SPY: Sharpe 0.72 vs SPY 0.75; return/drop 0.44 vs 0.49
- ✅ 7 Sample: 123 trades (need 100)

</details>

## What could I be wrong about?
- 10 years is mostly one long bull market. Trend rules earn their keep in long bear markets, which this period barely has.
- Everyone knows these rules, so some of their edge may already be gone.
- In a sudden crash (like 1987 or a 2020-style gap), a strategy that checks once a day or once a month reacts late.
- Paper fills are kinder than real ones, especially at the close.
