"""Writes the profit report into README.md and draws equity.png."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
START, END = "<!-- STATUS:START -->", "<!-- STATUS:END -->"


def money(x):
    return f"-${abs(x):,.2f}" if x < 0 else f"${x:,.2f}"


def pct(x):
    return f"{x:+.2%}"


def chart(state):
    h = [r for r in state["equity_history"] if r[1]]
    if len(h) < 2:
        return False
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd

    df = pd.DataFrame(h, columns=["date", "equity", "spy"]).set_index("date")
    df.index = pd.to_datetime(df.index)
    fig, ax = plt.subplots(figsize=(8, 3.6), dpi=110)
    ax.plot(df.index, (df.equity / df.equity.iloc[0] - 1) * 100, lw=2.2, color="#1f6feb", label="Your bot")
    if df.spy.notna().sum() > 1:
        s = df.spy.dropna()
        ax.plot(s.index, (s / s.iloc[0] - 1) * 100, lw=1.4, color="#8b949e", label="Just holding SPY")
    ax.axhline(0, color="#444", lw=0.6)
    ax.set_ylabel("Profit since start (%)")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.legend(frameon=False, loc="upper left")
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(ROOT / "equity.png")
    plt.close(fig)
    return True


def write(state, cfg, positions, equity, paper=True):
    start = state["start_equity"] or equity
    profit = equity - start
    hist = state["equity_history"]
    day = equity - hist[-2][1] if len(hist) >= 2 else 0.0
    status = ("PAUSED - " + state["pause_reason"]) if state["paused"] else "RUNNING"
    mode = "PAPER (fake money)" if paper else "LIVE (real money)"

    lines = [
        f"## {'🟢' if not state['paused'] else '⏸️'} {status}  ·  {mode}",
        "",
        "| | |",
        "|---|---|",
        f"| **Total profit** | **{money(profit)}  ({pct(profit / start if start else 0)})** |",
        f"| Last day | {money(day)} |",
        f"| Account value | {money(equity)} |",
        f"| Started | {state['start_date'] or '—'} with {money(start)} |",
        "",
    ]
    if chart(state):
        lines += ["![profit chart](equity.png)", ""]

    import json
    gf = ROOT / "state" / "gates.json"
    gates = json.loads(gf.read_text())["strategies"] if gf.exists() else {}
    lines += ["### Each strategy", "",
              "| Strategy | Tests passed | Share | Profit since start | Holding now |", "|---|---|---|---|---|"]
    names = list(dict.fromkeys(list(cfg["active"]) + list(cfg.get("configured", {}))))
    for name in names:
        p = cfg["active"].get(name)
        sl = state["sleeves"].get(name, {})
        held = ", ".join(f"{s} {w:.0%}" for s, w in sl.get("weights", {}).items()) or "cash"
        g = gates.get(name)
        ok = lambda v: v is True or str(v).lower() == "true"
        tests = (f"{sum(ok(v) for v in g['gates'].values())}/7"
                 + (" ✅" if ok(g["passed"]) else " ❌ benched")) if g else "—"
        lines.append(f"| {name} | {tests} | {p['allocation'] if p else 0:.0%} | "
                     f"{pct(sl.get('growth', 1.0) - 1)} | {held if p else '—'} |")

    lines += ["", "### Positions", "", "| Symbol | Shares | Value |", "|---|---|---|"]
    for s, v in sorted(positions.items()):
        lines.append(f"| {s} | {v['qty']:g} | {money(v['value'])} |")
    if not positions:
        lines.append("| — | | |")

    lines += ["", "<details><summary>Recent activity</summary>", "", "```"]
    lines += list(reversed(state["log"][-15:])) or ["(nothing yet)"]
    lines += ["```", "</details>"]

    block = START + "\n" + "\n".join(lines) + "\n" + END
    text = README.read_text() if README.exists() else START + "\n" + END
    text = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block, text, flags=re.S)
    README.write_text(text)
