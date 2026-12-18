"""Backtest + the 7 gates.

Every strategy must pass all 7 tests on past prices before it gets real (paper)
money. Strategies that fail are benched and their share goes to the ones that
pass. If none pass, the bot simply holds SPY (the baseline it has to beat).

Writes BACKTEST.md, backtest.png and state/gates.json.
"""
import copy
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .strategies import MONTHLY, lookback_needed, run_strategy, symbols_for

ROOT = Path(__file__).resolve().parent.parent
GATES = ROOT / "state" / "gates.json"
COST = 0.0005          # 0.05% per dollar traded (slippage); ETFs on Alpaca have no commission
REASONS = {
    "trend_gtaa": "Trends persist because investors under-react, then herd; selling below the 200-day average sidesteps most of the deepest crashes (Faber 2007, re-checked out of sample 2017).",
    "dual_momentum": "The stronger market tends to stay stronger for months, and stocks lagging T-bills usually signals a bear market (Antonacci 2012, tested back to 1950).",
    "rsi2_dip": "Forced or panicky selling in an uptrend overshoots for a few days and then snaps back; dip buyers get paid by short-term panic sellers (Connors 2008).",
    "hold": "Baseline: owning the market.",
    "vol_target": "Calm markets reward risk better than panicky ones, because returns don't rise as much as volatility does; cutting exposure when volatility spikes raises return per unit of risk (Moreira & Muir, Journal of Finance 2017).",
    "turn_of_month": "Paychecks, pension contributions and fund rebalancing flow into stocks around month-end, pushing prices up in a short, predictable window (Lakonishok & Smidt 1988; still present in recent studies).",
    "crypto_trend": "Crypto is driven by retail herding and momentum; staying in only above the 50-day average has historically kept most of the upside and sidestepped the -70%+ crashes (Grayscale Research 2023; Rozario et al. 2020).",
}
VARIANTS = {   # nearby settings for the robustness test
    "trend_gtaa": [("sma_days", 0.8), ("sma_days", 1.2)],
    "dual_momentum": [("lookback_days", 0.75), ("lookback_days", 1.25)],
    "rsi2_dip": [("rsi_entry", 0.5), ("rsi_entry", 1.5)],
    "dip_take_profit": [("buy_dip_pct", 0.75), ("buy_dip_pct", 1.25)],
    "vol_target": [("vol_days", 0.5), ("vol_days", 2.0)],
    "crypto_trend": [("sma_days", 0.6), ("sma_days", 2.0)],
}
SAMPLE_BY_MONTH = MONTHLY | {"vol_target"}   # always-invested strategies: count monthly decisions


# ------------------------------------------------------------------ core sim
def sleeve_series(p, closes, dates):
    """Daily gross return, turnover and trade count for one strategy."""
    rets = closes.pct_change().fillna(0)
    memo, prev = {}, {}
    gross, turn, trades = [0.0], [0.0], 0
    for i, d in enumerate(dates[:-1]):
        w = run_strategy("x", p, closes.loc[:d], memo, d)
        t = sum(abs(w.get(s, 0) - prev.get(s, 0)) for s in set(w) | set(prev))
        trades += sum(1 for s in w if s not in prev)          # new entries
        prev = dict(w)
        nxt = rets.loc[dates[i + 1]]
        gross.append(sum(x * nxt.get(s, 0) for s, x in w.items()))
        turn.append(t)
    return pd.Series(gross, index=dates), pd.Series(turn, index=dates), trades


def equity(gross, turn, cost=COST):
    return (1 + gross - turn * cost).cumprod()


def stats(eq):
    yrs = max((eq.index[-1] - eq.index[0]).days / 365.25, 1e-9)
    total = eq.iloc[-1] / eq.iloc[0] - 1
    cagr = (1 + total) ** (1 / yrs) - 1
    dd = float((eq / eq.cummax() - 1).min())
    r = eq.pct_change().dropna()
    sharpe = float(r.mean() / r.std() * np.sqrt(252)) if r.std() > 0 else 0.0
    mar = cagr / abs(dd) if dd < 0 else 0.0
    return dict(total=total, cagr=cagr, dd=dd, sharpe=sharpe, mar=mar)


def luck_drawdown(daily, sims=500, block=20, seed=7):
    """Monte Carlo: reshuffle the return history in 20-day blocks and return the
    95th-percentile worst drawdown (i.e. how bad a run of bad luck could get)."""
    rng = np.random.default_rng(seed)
    r = daily.values
    n = len(r)
    nb = n // block + 1
    worst = []
    for _ in range(sims):
        starts = rng.integers(0, n - block, nb)
        path = np.concatenate([r[s:s + block] for s in starts])[:n]
        eq = np.cumprod(1 + path)
        worst.append((eq / np.maximum.accumulate(eq) - 1).min())
    return float(np.percentile(worst, 5))


# ------------------------------------------------------------------ the 7 gates
def own_window(p, closes, dates):
    """A strategy is judged only on the dates its own prices exist (crypto starts later)."""
    first = max(closes[s].first_valid_index() for s in symbols_for(p))
    pos = closes.index.get_loc(first) + lookback_needed(p) + 5
    start = closes.index[min(pos, len(closes.index) - 2)]
    return dates[dates >= start]


def gates_for(name, p, closes, dates, base, spy_stats, risk):
    g, why = {}, {}
    gross, turn, trades = base
    cost = p.get("cost", COST)
    win = own_window(p, closes, dates)
    gross, turn = gross.loc[win], turn.loc[win]
    spy = closes["SPY"].loc[win]
    spy_stats = stats(spy / spy.iloc[0])
    eq = equity(gross, turn, cost)
    st = stats(eq)

    # 1 Reason: a written explanation of who loses and why
    reason = p.get("reason") or REASONS.get(p["type"], "")
    g["1 Reason"] = bool(reason.strip())
    why["1 Reason"] = reason or "no reason written - add `reason:` in strategies.yaml"

    # 2 Costs: still makes money with double the trading costs
    st2 = stats(equity(gross, turn, cost * 2))
    g["2 Costs x2"] = st2["cagr"] > 0
    why["2 Costs x2"] = f"{st2['cagr']:+.1%}/yr with double costs"

    # 3 Out of sample: profitable in both halves of history, not just one lucky stretch
    mid = len(eq) // 2
    a, b = stats(eq.iloc[:mid]), stats(eq.iloc[mid:])
    g["3 Both halves"] = a["cagr"] > 0 and b["cagr"] > 0
    why["3 Both halves"] = f"first half {a['cagr']:+.1%}/yr, second half {b['cagr']:+.1%}/yr"

    # 4 Robustness: nearby settings also work (no cliff = not curve-fit)
    res = []
    for key, f in VARIANTS.get(p["type"], []):
        q = copy.deepcopy(p)
        q[key] = type(p[key])(round(p[key] * f)) if isinstance(p[key], int) else p[key] * f
        vg, vt, _ = sleeve_series(q, closes, dates)
        vs = stats(equity(vg.loc[win], vt.loc[win], cost))
        res.append(vs)
    g["4 Robust"] = all(v["cagr"] > 0 and v["sharpe"] > 0.5 * st["sharpe"] for v in res) if res else True
    why["4 Robust"] = ", ".join(f"{v['cagr']:+.1%}/yr" for v in res) or "n/a"

    # 5 Luck check: a bad-luck reshuffle of its history stays inside the drawdown brake
    worst = luck_drawdown(eq.pct_change().fillna(0))
    acct = worst * p["allocation"] if p["type"] != "hold" else worst
    g["5 Luck"] = abs(acct) < risk["max_drawdown_pause"] or p["type"] == "hold"
    why["5 Luck"] = f"bad-luck drop {worst:.0%} of its slice = {acct:.1%} of account"

    # 6 Baseline: better risk-adjusted than just holding SPY
    g["6 Beats SPY"] = st["sharpe"] > spy_stats["sharpe"] or st["mar"] > spy_stats["mar"]
    why["6 Beats SPY"] = (f"Sharpe {st['sharpe']:.2f} vs SPY {spy_stats['sharpe']:.2f}; "
                          f"return/drop {st['mar']:.2f} vs {spy_stats['mar']:.2f}")

    # 7 Sample: enough decisions to be more than noise
    if p["type"] in SAMPLE_BY_MONTH:
        n, need = len(pd.Series(win).dt.to_period("M").unique()), 100
        why["7 Sample"] = f"{n} monthly decisions (need {need})"
    else:
        n, need = trades, 100
        why["7 Sample"] = f"{n} trades (need {need})"
    g["7 Sample"] = n >= need

    why["window"] = f"{win[0]:%b %Y} - {win[-1]:%b %Y}"
    return dict(passed=all(g.values()), gates=g, why=why, stats=st, trades=trades)


# ------------------------------------------------------------------ report
def write_report(cfg, closes):
    closes = closes.sort_index().ffill()
    warm = max(lookback_needed(p) for p in cfg["active"].values()) + 5
    dates = closes.index[warm:]
    spy_eq = closes["SPY"].loc[dates] / closes["SPY"].loc[dates].iloc[0]
    spy_stats = stats(spy_eq)

    results, series = {}, {}
    for name, p in cfg["active"].items():
        base = sleeve_series(p, closes, dates)
        series[name] = base
        results[name] = gates_for(name, p, closes, dates, base, spy_stats, cfg["risk"])

    alloc = effective_allocations(cfg, {n: r["passed"] for n, r in results.items()})
    cost_of = {n: p.get("cost", COST) for n, p in cfg["active"].items()}

    def combo(weights):
        g = sum(weights[n] * (series[n][0] - series[n][1] * cost_of[n]) for n in weights if n in series)
        if "baseline_spy" in weights:
            g = g + weights["baseline_spy"] * closes["SPY"].loc[dates].pct_change().fillna(0)
        return (1 + g).cumprod()

    curves = {n: equity(*series[n][:2], cost_of[n]) for n in series}
    curves["ALL STRATEGIES"] = combo({n: p["allocation"] for n, p in cfg["active"].items()})
    curves["YOUR BOT (only winners)"] = combo(alloc)
    curves["Just holding SPY"] = spy_eq
    eqdf = pd.DataFrame(curves)

    # gates.json for the live bot
    GATES.parent.mkdir(parents=True, exist_ok=True)
    GATES.write_text(json.dumps({
        "tested": f"{dates[0]:%Y-%m-%d} to {dates[-1]:%Y-%m-%d}",
        "strategies": {n: {"passed": bool(r["passed"]), "gates": {k: bool(v) for k, v in r["gates"].items()},
                           "why": r["why"]} for n, r in results.items()},
        "allocations": alloc,
    }, indent=2, default=str))

    # chart
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=110)
    for c in eqdf.columns:
        st = (dict(lw=2.8, color="#1f6feb") if c.startswith("YOUR") else
              dict(lw=1.6, color="#8b949e", ls="--") if c.startswith("Just") else dict(lw=1, alpha=0.75))
        ax.plot(eqdf.index, (eqdf[c] - 1) * 100, label=c, **st)
    ax.set_ylabel("Growth (%)")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(ROOT / "backtest.png")
    plt.close(fig)

    # markdown
    rows = ["| | Total | Per year | Worst drop | Sharpe |", "|---|---|---|---|---|"]
    for c in eqdf.columns:
        s = stats(eqdf[c])
        b = "**" if c.startswith("YOUR") else ""
        rows.append(f"| {b}{c}{b} | {s['total']:+.0%} | {s['cagr']:+.1%} | {s['dd']:.0%} | {s['sharpe']:.2f} |")
    gate_names = list(next(iter(results.values()))["gates"])
    grows = ["| Strategy | " + " | ".join(gate_names) + " | Result | Gets |",
             "|---|" + "---|" * (len(gate_names) + 2)]
    for n, r in results.items():
        marks = " | ".join("✅" if r["gates"][k] else "❌" for k in gate_names)
        grows.append(f"| {n} | {marks} | {'**PASS**' if r['passed'] else 'benched'} | {alloc.get(n, 0):.0%} |")
    if "baseline_spy" in alloc:
        grows.append(f"| baseline_spy (fallback) | | | | | | | | hold | {alloc['baseline_spy']:.0%} |")
    detail = []
    for n, r in results.items():
        detail += [f"**{n}** (tested {r['why']['window']})", ""] + [f"- {'✅' if r['gates'][k] else '❌'} {k}: {r['why'][k]}" for k in gate_names] + [""]

    md = [
        "# Backtest and the 7 gates",
        "",
        f"Tested **{dates[0]:%b %Y} – {dates[-1]:%b %Y}** on daily prices adjusted for dividends and splits, "
        "with 0.05% slippage per trade. A strategy has to pass **all 7 tests** to get money. If it fails, "
        "its share goes to the strategies that passed. If nothing passes, the bot just holds SPY.",
        "",
        "> These are simulations, not promises. Live results are usually worse than backtests.",
        "",
        "## Results", "", *rows, "", "![backtest](backtest.png)", "",
        "## Gates", "", *grows, "", "<details><summary>Why each test passed or failed</summary>", "", *detail,
        "</details>", "",
        "## What could I be wrong about?",
        "- 10 years is mostly one long bull market. Trend rules earn their keep in long bear markets, which this period barely has.",
        "- Everyone knows these rules, so some of their edge may already be gone.",
        "- In a sudden crash (like 1987 or a 2020-style gap), a strategy that checks once a day or once a month reacts late.",
        "- Paper fills are kinder than real ones, especially at the close.",
    ]
    (ROOT / "BACKTEST.md").write_text("\n".join(md) + "\n")
    return eqdf, results


def effective_allocations(cfg, passed):
    """Move benched strategies' money to the winners; no winners -> hold SPY."""
    active = cfg["active"]
    total = sum(p["allocation"] for p in active.values())
    winners = {n: p["allocation"] for n, p in active.items() if passed.get(n, True)}
    if not winners:
        return {"baseline_spy": round(total, 4)}
    cap_all = cfg["risk"].get("max_share_per_strategy", 0.5)
    scale = total / sum(winners.values())
    out = {n: round(min(a * scale, active[n].get("max_share", cap_all)), 4) for n, a in winners.items()}
    left = round(total - sum(out.values()), 4)
    if left > 0.001:                 # anything a winner can't take (caps) goes to the baseline
        out["baseline_spy"] = left
    return out


def run(broker, cfg):
    cfg = {**cfg, "active": cfg.get("configured", cfg["active"])}   # test everything you configured
    syms = sorted({s for p in cfg["active"].values() for s in symbols_for(p)} | {"SPY"})
    closes = broker.closes(syms, pd.Timestamp("2016-01-01"))
    return write_report(cfg, closes)
