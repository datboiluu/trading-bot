"""Command line:  python -m bot run | run-now | pause | resume | sellall | backtest"""
import sys
from pathlib import Path

from . import backtest, engine
from .broker import AlpacaBroker


PAPER_DAYS_BEFORE_LIVE = 60


def live_allowed(mode):
    """Real money only after 60+ trading days of paper results that made money."""
    if mode != "live":
        return "paper"
    st = engine.load_state()
    h = [x for x in st.get("paper_record", st["equity_history"])]
    days = len(h)
    profit = (h[-1][1] / h[0][1] - 1) if days >= 2 else 0
    if st.get("account_mode") == "live" or (days >= PAPER_DAYS_BEFORE_LIVE and profit > 0):
        if st.get("account_mode") != "live":          # first live run: start a fresh record
            st["paper_record"] = st["equity_history"]
            st.update(account_mode="live", equity_history=[], start_equity=None,
                      start_date=None, peak_equity=None, last_prices={}, sleeves={})
            engine.save_state(st)
        return "live"
    print(f"LIVE LOCKED: {days}/{PAPER_DAYS_BEFORE_LIVE} paper days, paper profit {profit:+.1%}. Staying on paper.")
    return "paper"


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    cfg = engine.load_config()
    mode = live_allowed(cfg.get("mode", "paper"))
    broker = AlpacaBroker(mode)
    if cmd in ("run", "run-now"):
        if not (engine.ROOT / "BACKTEST.md").exists():
            try:
                backtest.run(broker, cfg)
            except Exception as e:  # noqa: BLE001
                print("backtest skipped:", e)
        engine.run(broker, cfg, force=(cmd == "run-now"))
    elif cmd in ("pause", "resume", "sellall"):
        engine.control(broker, cmd)
    elif cmd == "backtest":
        backtest.run(broker, cfg)
    else:
        sys.exit(f"unknown command {cmd}")


if __name__ == "__main__":
    main()
