"""Strategy rules.

Every strategy is a function:
    fn(closes: DataFrame, params: dict, memo: dict) -> dict[symbol, weight]

closes  - daily closing prices up to "today" (rows = dates, columns = symbols)
params  - the strategy's block from strategies.yaml
memo    - a small dict the strategy can use to remember things between days
          (it is saved in state/state.json)

The returned weights are fractions of the strategy's own slice and must add
up to 1.0 or less (anything left over stays in cash).
"""
import pandas as pd

MONTHLY = {"trend_gtaa", "dual_momentum"}


def sma(s: pd.Series, n: int) -> float:
    return float(s.iloc[-n:].mean())


def rsi(s: pd.Series, n: int = 2) -> float:
    """Wilder's RSI on the last value of the series."""
    d = s.diff().dropna()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    if dn.iloc[-1] == 0:
        return 100.0
    return float(100 - 100 / (1 + up.iloc[-1] / dn.iloc[-1]))


def symbols_for(p: dict) -> list:
    t = p["type"]
    if t == "trend_gtaa":
        return list(p["assets"]) + [p["safe_asset"]]
    if t == "dual_momentum":
        return [p["us_stocks"], p["intl_stocks"], p["bonds"], p["tbills"]]
    if t in ("rsi2_dip", "dip_take_profit", "hold", "crypto_trend"):
        return list(p["symbols"])
    if t in ("vol_target", "turn_of_month"):
        return [p["symbol"], p["safe_asset"]]
    raise ValueError(f"unknown strategy type {t}")


def lookback_needed(p: dict) -> int:
    t = p["type"]
    return {
        "trend_gtaa": p.get("sma_days", 200),
        "dual_momentum": p.get("lookback_days", 252) + 1,
        "rsi2_dip": p.get("trend_sma_days", 200),
        "dip_take_profit": p.get("lookback_days", 20),
        "hold": 1,
        "vol_target": p.get("vol_days", 20) + 1,
        "turn_of_month": 1,
        "crypto_trend": p.get("sma_days", 50),
    }[t]


def trend_gtaa(c, p, memo):
    n, safe = p.get("sma_days", 200), p["safe_asset"]
    slice_ = 1.0 / len(p["assets"])
    w = {}
    for a in p["assets"]:
        s = c[a].dropna()
        if len(s) >= n and s.iloc[-1] > sma(s, n):
            w[a] = w.get(a, 0) + slice_
        else:
            w[safe] = w.get(safe, 0) + slice_
    return w


def dual_momentum(c, p, memo):
    n = p.get("lookback_days", 252)

    def ret(sym):
        s = c[sym].dropna()
        return s.iloc[-1] / s.iloc[-n - 1] - 1 if len(s) > n else float("nan")

    us, intl, tb = ret(p["us_stocks"]), ret(p["intl_stocks"]), ret(p["tbills"])
    if pd.isna(us) or pd.isna(tb):
        return {p["bonds"]: 1.0}
    if us > tb:
        pick = p["intl_stocks"] if (not pd.isna(intl) and intl > us) else p["us_stocks"]
        return {pick: 1.0}
    return {p["bonds"]: 1.0}


def rsi2_dip(c, p, memo):
    syms = p["symbols"]
    held = set(memo.get("held", []))
    for s in syms:
        px = c[s].dropna()
        if len(px) < p.get("trend_sma_days", 200):
            continue
        last = px.iloc[-1]
        if s in held:
            if last > sma(px, p.get("exit_sma_days", 5)):
                held.discard(s)          # bounce -> exit
        elif last > sma(px, p.get("trend_sma_days", 200)) and rsi(px, 2) < p.get("rsi_entry", 10):
            held.add(s)                  # oversold in an uptrend -> enter
    memo["held"] = sorted(held)
    return {s: 1.0 / len(syms) for s in held}


def dip_take_profit(c, p, memo):
    syms = p["symbols"]
    entries = memo.setdefault("entries", {})
    for s in syms:
        px = c[s].dropna()
        if len(px) < p["lookback_days"]:
            continue
        last = float(px.iloc[-1])
        if s in entries:
            chg = last / entries[s] - 1
            if chg >= p["take_profit_pct"] / 100 or chg <= -p["stop_loss_pct"] / 100:
                del entries[s]
        elif last <= px.iloc[-p["lookback_days"]:].max() * (1 - p["buy_dip_pct"] / 100):
            entries[s] = last
    return {s: 1.0 / len(syms) for s in entries}


def vol_target(c, p, memo):
    """Own less stock when the market is jumpy, more when it's calm (Moreira & Muir 2017)."""
    s = c[p["symbol"]].dropna()
    n = p.get("vol_days", 20)
    if len(s) <= n:
        return {p["safe_asset"]: 1.0}
    vol = float(s.pct_change().iloc[-n:].std() * (252 ** 0.5))
    w = min(1.0, p.get("target_vol", 0.15) / vol) if vol > 0 else 1.0
    w = round(w * 10) / 10            # steps of 10% so it doesn't trade every day
    out = {p["symbol"]: w}
    if w < 1:
        out[p["safe_asset"]] = round(1 - w, 4)
    return out


def turn_of_month(c, p, memo):
    """Own stocks only from 2 days before month-end through the 3rd day of the new month."""
    d = c.index[-1]
    month_end = d + pd.offsets.MonthEnd(0)
    days_left = len(pd.bdate_range(d + pd.Timedelta(days=1), month_end))
    day_num = len(pd.bdate_range(d.replace(day=1), d))
    if days_left <= 1 or day_num <= 2:
        return {p["symbol"]: 1.0}
    return {p["safe_asset"]: 1.0}


def crypto_trend(c, p, memo):
    """Hold each coin only while it is above its 50-day average; otherwise cash."""
    n = p.get("sma_days", 50)
    syms = p["symbols"]
    on = [s for s in syms if s in c and len(c[s].dropna()) >= n
          and c[s].dropna().iloc[-1] > sma(c[s].dropna(), n)]
    return {s: 1.0 / len(syms) for s in on}


def hold(c, p, memo):
    return {s: 1.0 / len(p["symbols"]) for s in p["symbols"]}


REGISTRY = {
    "hold": hold,
    "vol_target": vol_target,
    "turn_of_month": turn_of_month,
    "crypto_trend": crypto_trend,
    "trend_gtaa": trend_gtaa,
    "dual_momentum": dual_momentum,
    "rsi2_dip": rsi2_dip,
    "dip_take_profit": dip_take_profit,
}


def run_strategy(name, p, closes, memo, today, force=False):
    """Return this sleeve's weights for today. Monthly strategies only
    change their holdings on the first run of a new month."""
    month = today.strftime("%Y-%m")
    if p["type"] in MONTHLY and not force and memo.get("month") == month and "weights" in memo:
        return memo["weights"]
    w = REGISTRY[p["type"]](closes, p, memo)
    memo["weights"], memo["month"] = w, month
    return w
