"""The daily run: read prices, ask each strategy what it wants, trade the difference."""
import json
import math
import time
from datetime import timedelta
from pathlib import Path

import pandas as pd
import yaml

from . import report
from .strategies import lookback_needed, run_strategy, symbols_for

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state" / "state.json"
CONFIG = ROOT / "strategies.yaml"


# ---------------------------------------------------------------- helpers
def load_config(path=CONFIG):
    cfg = yaml.safe_load(Path(path).read_text())
    active = {k: v for k, v in cfg["strategies"].items() if v.get("enabled")}
    total = sum(v["allocation"] for v in active.values())
    if total > 1.0001:
        raise ValueError(f"strategy allocations add up to {total:.2f}; they must be 1.0 or less")
    cfg["configured"] = active
    cfg["active"] = apply_gates(active)
    return cfg


def apply_gates(active):
    """Use the backtest's verdict: benched strategies get 0, winners share their money.
    If the gate results are for a different set of strategies (you just edited the
    file), use your allocations until the backtest re-runs."""
    gf = ROOT / "state" / "gates.json"
    if not gf.exists():
        return active
    g = json.loads(gf.read_text())
    if set(g["strategies"]) != set(active):
        return active
    out = {}
    for n, a in g["allocations"].items():
        if n == "baseline_spy":
            out[n] = {"type": "hold", "symbols": ["SPY"], "allocation": a, "enabled": True}
        elif n in active:
            out[n] = {**active[n], "allocation": a}
    return out


def load_state(path=STATE):
    if Path(path).exists():
        return json.loads(Path(path).read_text())
    return {"paused": False, "pause_reason": "", "start_equity": None, "start_date": None,
            "peak_equity": None, "equity_history": [], "sleeves": {}, "last_prices": {},
            "last_trade_date": None, "log": []}


def save_state(state, path=STATE):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    state["log"] = state["log"][-60:]
    Path(path).write_text(json.dumps(state, indent=2, default=str))


def log(state, msg, now=None):
    stamp = (now or pd.Timestamp.now(tz="America/New_York")).strftime("%Y-%m-%d %H:%M")
    print(f"[{stamp}] {msg}")
    state["log"].append(f"{stamp}  {msg}")


def round_qty(q, fractional):
    return math.floor(q * 1e4) / 1e4 if fractional else float(math.floor(q))


TRADES = ROOT / "trades.csv"


def log_trade(date, sym, side, qty, price, target_w, sleeves, paper):
    new = not TRADES.exists()
    with open(TRADES, "a") as f:
        if new:
            f.write("date,mode,symbol,side,qty,price,est_value,target_weight,strategies\n")
        val = (qty or 0) * (price or 0)
        f.write(f"{date},{'paper' if paper else 'live'},{sym},{side},{qty:g},{price or ''},"
                f"{val:.2f},{target_w:.4f},{'+'.join(sleeves)}\n")


# ---------------------------------------------------------------- daily run
def run(broker, cfg=None, state=None, force=False, now=None, save=True):
    cfg = cfg or load_config()
    state = state or load_state()
    clock = broker.clock()
    now = now or pd.Timestamp(clock["now"]).tz_convert("America/New_York")
    today = now.normalize().tz_localize(None)
    today_s = today.strftime("%Y-%m-%d")

    equity = broker.equity()
    if state["start_equity"] is None:
        state["start_equity"], state["start_date"] = equity, today_s
    state["peak_equity"] = max(state["peak_equity"] or equity, equity)

    def finish(msg, record=True):
        if record:
            log(state, msg, now)
        else:
            print(msg)
        if save:
            save_state(state)
        try:
            report.write(state, cfg, broker.positions(), equity, paper=broker.paper)
        except Exception as e:  # noqa: BLE001  - the report must never break trading
            print("report failed:", e)
        return state

    if state["paused"]:
        return finish(f"Paused ({state['pause_reason']}) - no trades.")

    if not force:
        if not clock["is_open"]:
            return finish("Market closed - nothing to do.", record=False)
        mins_left = (pd.Timestamp(clock["next_close"]) - pd.Timestamp(clock["now"])).total_seconds() / 60
        if not (2 <= mins_left <= 75):
            return finish(f"{mins_left:.0f} min to close - waiting for the end-of-day window.", record=False)
        if state["last_trade_date"] == today_s:
            return finish("Already traded today.", record=False)

    # rule: after a 3%+ down day, no new buying today (selling still allowed)
    day_limit = cfg["risk"].get("daily_loss_stop", 0.03)
    last_eq = state["equity_history"][-1][1] if state["equity_history"] else equity
    no_buys = equity < last_eq * (1 - day_limit)

    # risk brake
    dd_limit = cfg["risk"]["max_drawdown_pause"]
    if equity < state["peak_equity"] * (1 - dd_limit):
        state["paused"] = True
        state["pause_reason"] = f"auto-pause: account fell {dd_limit:.0%} below its peak"
        return finish("Drawdown limit hit - bot paused itself. Positions kept. Press Resume to continue.")

    # prices
    syms = sorted({s for p in cfg["active"].values() for s in symbols_for(p)})
    need = max(lookback_needed(p) for p in cfg["active"].values())
    start = today - timedelta(days=int(need * 1.6) + 30)
    closes = broker.closes(syms, start)
    latest = broker.latest_prices(syms)
    closes.loc[today, list(latest)] = pd.Series(latest)   # today's near-close price
    closes = closes.sort_index().ffill()

    # update each sleeve's virtual performance, then ask it for new weights
    target = {}
    for name, p in cfg["active"].items():
        sl = state["sleeves"].setdefault(name, {"memo": {}, "growth": 1.0, "weights": {}})
        r = sum(w * (latest[s] / state["last_prices"][s] - 1)
                for s, w in sl["weights"].items() if s in state["last_prices"] and s in latest)
        sl["growth"] *= 1 + r
        w = run_strategy(name, p, closes, sl["memo"], today)
        sl["weights"] = w
        for s, x in w.items():
            target[s] = target.get(s, 0) + p["allocation"] * x
    state["last_prices"].update(latest)

    # trade the difference: sells first, then buys
    pos = broker.positions()
    band, min_d = cfg["risk"]["rebalance_band"], cfg["risk"]["min_trade_dollars"]
    orders = []
    for s in sorted(set(target) | set(pos)):
        have = pos.get(s, {}).get("value", 0.0)
        want = target.get(s, 0.0) * equity
        diff = want - have
        if want == 0 and have != 0:
            orders.append(("close", s, None))
        elif abs(diff) >= max(min_d, band * equity) and s in latest:
            qty = round_qty(abs(diff) / latest[s], broker.fractionable(s))
            if qty > 0:
                orders.append(("buy" if diff > 0 else "sell", s, qty))

    done = []
    if no_buys and any(o[0] == "buy" for o in orders):
        log(state, f"Down more than {day_limit:.0%} today - skipping new buys until tomorrow.", now)
        orders = [o for o in orders if o[0] != "buy"]
    for kind in ("close", "sell", "buy"):
        batch = [o for o in orders if o[0] == kind]
        if kind == "buy" and done:
            time.sleep(3)   # let sells settle before buying
        for _, s, q in batch:
            try:
                getattr(broker, kind)(s, *([q] if q else []))
                done.append(f"{kind} {s}" + (f" {q:g}" if q else ""))
                held_q = pos.get(s, {}).get("qty", 0)
                log_trade(today_s, s, kind, q if q else held_q, latest.get(s), target.get(s, 0),
                          [n for n, sl in state["sleeves"].items() if s in sl.get("weights", {})],
                          broker.paper)
            except Exception as e:  # noqa: BLE001
                log(state, f"order failed: {kind} {s}: {e}", now)

    state["last_trade_date"] = today_s
    spy = latest.get("SPY")
    hist = [h for h in state["equity_history"] if h[0] != today_s]
    hist.append([today_s, equity, spy])
    state["equity_history"] = hist
    return finish("Trades: " + (", ".join(done) if done else "none needed (already on target)"))


# ---------------------------------------------------------------- buttons
def control(broker, action):
    state = load_state()
    cfg = load_config()
    now = pd.Timestamp.now(tz="America/New_York")
    if action == "pause":
        state["paused"], state["pause_reason"] = True, "paused by you"
        log(state, "Paused by you. Holding current positions, no new trades.", now)
    elif action == "resume":
        state["paused"], state["pause_reason"] = False, ""
        state["peak_equity"] = broker.equity()   # reset the drawdown brake
        log(state, "Resumed. Will trade at the next end-of-day window.", now)
    elif action == "sellall":
        broker.close_all()
        state["paused"], state["pause_reason"] = True, "sold everything and stopped"
        for sl in state["sleeves"].values():
            sl["weights"], sl["memo"] = {}, {}
        log(state, "SOLD EVERYTHING and stopped. Press Resume to start again.", now)
    time.sleep(2)
    report.write(state, cfg, broker.positions(), broker.equity(), paper=broker.paper)
    save_state(state)
