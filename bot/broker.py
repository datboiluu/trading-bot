"""Thin wrapper around Alpaca so the rest of the bot doesn't care about the API."""
import os
from datetime import datetime, timedelta, timezone

import pandas as pd


class AlpacaBroker:
    def __init__(self, mode="paper"):
        from alpaca.data.historical import StockHistoricalDataClient
        from alpaca.trading.client import TradingClient

        key = os.environ["ALPACA_API_KEY"].strip()
        secret = os.environ["ALPACA_SECRET_KEY"].strip()
        live = mode == "live" and os.environ.get("LIVE_TRADING_CONFIRM", "").strip() == "I_UNDERSTAND_REAL_MONEY"
        self.paper = not live
        self.trading = TradingClient(key, secret, paper=self.paper)
        self.data = StockHistoricalDataClient(key, secret)
        self._frac = {}

    # ---- account -------------------------------------------------------
    def clock(self):
        c = self.trading.get_clock()
        return {"is_open": c.is_open, "now": c.timestamp, "next_close": c.next_close}

    def equity(self) -> float:
        return float(self.trading.get_account().equity)

    def positions(self) -> dict:
        return {p.symbol: {"qty": float(p.qty), "value": float(p.market_value)}
                for p in self.trading.get_all_positions()}

    # ---- market data ---------------------------------------------------
    def closes(self, symbols, start, end=None) -> pd.DataFrame:
        from alpaca.data.enums import Adjustment, DataFeed
        from alpaca.data.requests import StockBarsRequest
        from alpaca.data.timeframe import TimeFrame

        end = end or datetime.now(timezone.utc) - timedelta(minutes=20)
        last_err = None
        for feed in (DataFeed.SIP, DataFeed.IEX):   # SIP = full market; IEX fallback
            try:
                req = StockBarsRequest(symbol_or_symbols=list(symbols), timeframe=TimeFrame.Day,
                                       start=start, end=end, adjustment=Adjustment.ALL, feed=feed)
                df = self.data.get_stock_bars(req).df
                if df.empty:
                    continue
                out = df["close"].unstack(level=0)
                out.index = pd.to_datetime(out.index).tz_convert("America/New_York").normalize().tz_localize(None)
                return out.sort_index()
            except Exception as e:  # noqa: BLE001
                last_err = e
        raise RuntimeError(f"could not load price history: {last_err}")

    def latest_prices(self, symbols) -> dict:
        from alpaca.data.enums import DataFeed
        from alpaca.data.requests import StockLatestTradeRequest

        r = self.data.get_stock_latest_trade(
            StockLatestTradeRequest(symbol_or_symbols=list(symbols), feed=DataFeed.IEX))
        return {s: float(t.price) for s, t in r.items()}

    # ---- orders --------------------------------------------------------
    def fractionable(self, sym) -> bool:
        if sym not in self._frac:
            a = self.trading.get_asset(sym)
            self._frac[sym] = bool(a.fractionable)
        return self._frac[sym]

    def _order(self, sym, qty, side):
        from alpaca.trading.enums import OrderSide, TimeInForce
        from alpaca.trading.requests import MarketOrderRequest

        self.trading.submit_order(MarketOrderRequest(
            symbol=sym, qty=qty, time_in_force=TimeInForce.DAY,
            side=OrderSide.BUY if side == "buy" else OrderSide.SELL))

    def buy(self, sym, qty):
        self._order(sym, qty, "buy")

    def sell(self, sym, qty):
        self._order(sym, qty, "sell")

    def close(self, sym):
        self.trading.close_position(sym)

    def close_all(self):
        self.trading.close_all_positions(cancel_orders=True)
