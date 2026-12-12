"""Cheap Options Scan on FMP + tastytrade with Yahoo only as a backup (Dec 2026): helper checks and one full
offline scan of three made-up stocks. Run: python -m pytest -q tests/test_cheap_fmp.py"""
import os
import sys
import types
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import cheap_options as co  # noqa: E402

NY = ZoneInfo("America/New_York")
NOW = datetime.now(NY)
TODAY = NOW.date()
EXP = TODAY + timedelta(days=30)


def bars(n=125, seed=1, newest=TODAY - timedelta(days=1)):
    """Made-up daily bars ending yesterday, about 32% yearly volatility, no jump days."""
    rng = np.random.default_rng(seed)
    closes = 100 * np.exp(np.cumsum(rng.normal(0, 0.02, n)))
    closes = closes / closes[-1] * 100  # end at $100, the made-up strike
    idx = pd.DatetimeIndex([pd.Timestamp(newest - timedelta(days=n - 1 - i)) for i in range(n)])
    return pd.DataFrame({"Open": closes, "High": closes * 1.01, "Low": closes * 0.99, "Close": closes,
                         "Volume": 1000.0}, index=idx)


def quote(price=100.0, when=NOW):
    return [{"price": price, "open": 99.0, "dayHigh": 101.0, "dayLow": 98.0, "volume": 500, "timestamp": when.timestamp()}]


def test_fmp_history_adds_todays_bar(monkeypatch):
    monkeypatch.setattr(co, "fmp_bars", lambda t, start, adjusted=True: bars())
    monkeypatch.setattr(co, "fmp_get", lambda path, **p: quote(101.5))
    h = co.fmp_history("AAA", TODAY, NY)
    assert len(h) == 126 and h.index[-1].date() == TODAY and h["Close"].iloc[-1] == 101.5


def test_fmp_history_no_todays_bar_when_quote_is_old_and_none_when_stale(monkeypatch):
    monkeypatch.setattr(co, "fmp_bars", lambda t, start, adjusted=True: bars())
    monkeypatch.setattr(co, "fmp_get", lambda path, **p: quote(when=NOW - timedelta(days=1)))
    assert len(co.fmp_history("AAA", TODAY, NY)) == 125
    monkeypatch.setattr(co, "fmp_bars", lambda t, start, adjusted=True: bars(newest=TODAY - timedelta(days=10)))
    assert co.fmp_history("AAA", TODAY, NY) is None  # over a week old: the scan uses Yahoo


def test_fmp_earnings_dates(monkeypatch):
    monkeypatch.setattr(co, "fmp_get", lambda path, **p: [{"date": "2027-02-04"}, {"date": "2026-11-02"}])
    assert [str(d) for d in co.fmp_earnings_dates("AAPL")] == ["2027-02-04", "2026-11-02"]
    monkeypatch.setattr(co, "fmp_get", lambda path, **p: None)
    assert co.fmp_earnings_dates("AAPL") is None


def run_scan(monkeypatch, tmp_path, fmp_earnings, tasty_report_dates, yahoo_calls):
    """One full scan of AAA, BBB, CCC with fake FMP, tastytrade and Yahoo replies. Returns the alert text."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "screens").mkdir()
    monkeypatch.setattr(co, "get_sp500", lambda: ["AAA", "BBB", "CCC"])
    monkeypatch.setattr(co.time, "sleep", lambda s: None)
    monkeypatch.setattr(co, "fmp_bars", lambda t, start, adjusted=True: bars(seed={"AAA": 1, "BBB": 2, "CCC": 3}.get(t, 4)))

    def fmp_get(path, **p):
        if path == "treasury-rates":
            return [{"date": str(TODAY), "month3": 4.37}]
        if path == "quote":
            return quote()
        if path == "earnings":
            return fmp_earnings.get(p["symbol"])
        return None
    monkeypatch.setattr(co, "fmp_get", fmp_get)

    def tt_get(path, params):
        if path == "/market-metrics":
            return {"data": {"items": [{"symbol": s, "implied-volatility-percentile": "0.10",
                                        "earnings": {"expected-report-date": str(tasty_report_dates[s])}}
                                       for s in params["symbols"].split(",")]}}
        if path.endswith("/nested"):
            t = path.split("/")[2]
            return {"data": {"items": [{"option-chain-type": "Standard", "expirations": [
                {"expiration-date": str(EXP), "strikes": [{"strike-price": "100.0", "call": t + "C", "put": t + "P"}]}]}]}}
        if "earnings-reports" in path:
            return {"data": {"items": []}}
        if path == "/market-data/by-type":
            t = params["equity"]
            oi = None if t == "CCC" else 500  # CCC: tastytrade has no open interest -> Yahoo's chain
            return {"data": {"items": [
                {"symbol": t, "bid": "99.98", "ask": "100.02"},
                {"symbol": t + "C", "bid": "1.70", "ask": "1.76", "open-interest": oi},
                {"symbol": t + "P", "bid": "1.70", "ask": "1.76", "open-interest": oi}]}}
        raise AssertionError(path)
    monkeypatch.setattr(co, "tt_get", tt_get)

    class FakeYahoo:
        def __init__(self, t):
            self.t = t

        def option_chain(self, exp):
            yahoo_calls.append(("option_chain", self.t))
            df = pd.DataFrame({"strike": [100.0], "openInterest": [300]})
            return types.SimpleNamespace(calls=df, puts=df)

        def get_earnings_dates(self, limit=8):
            yahoo_calls.append(("earnings", self.t))
            return None

        def history(self, **k):
            yahoo_calls.append(("history", self.t))
            return pd.DataFrame()
    monkeypatch.setattr(co.yf, "Ticker", FakeYahoo)
    co.main()
    path = tmp_path / "ntfy_message.txt"
    return path.read_text() if path.exists() else ""


def test_full_scan_on_fmp_and_tastytrade(monkeypatch, tmp_path):
    yahoo_calls = []
    stale = TODAY - timedelta(days=40)  # tastytrade still showing the LAST report's date
    msg = run_scan(monkeypatch, tmp_path,
                   fmp_earnings={"AAA": [{"date": str(TODAY + timedelta(days=10))}],  # reports before expiration
                                 "BBB": [{"date": str(TODAY + timedelta(days=90))}]},
                   tasty_report_dates={"AAA": stale, "BBB": stale, "CCC": TODAY + timedelta(days=90)},
                   yahoo_calls=yahoo_calls)
    page = (tmp_path / "screens" / "cheap_options.md").read_text()
    assert "| BBB |" in page and "| CCC |" in page and "| AAA |" not in page  # AAA skipped for its earnings
    assert "BBB" in msg and "CCC" in msg and "AAA" not in msg
    # Yahoo was only asked for CCC's open interest; no Yahoo prices or earnings dates
    assert yahoo_calls == [("option_chain", "CCC")]
