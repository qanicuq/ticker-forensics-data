"""Paper track, Diamond Screen prices and call scoring use FMP first, Yahoo only for tickers FMP can't give (Dec 12 2026)."""
import sys
import types

import pandas as pd

import diamond_screen
import paper_track
import score_calls


LAST = pd.Timestamp.today().normalize() - pd.offsets.BDay(2)  # a finished trading day whenever the test runs


def bars(n, last_close=10.0):
    idx = pd.bdate_range(end=LAST, periods=n)
    close = [last_close] * n
    return pd.DataFrame({"Open": close, "High": close, "Low": [c - 1 for c in close], "Close": close,
                         "Volume": [1000] * n}, index=idx)


def fake_fmp(table):
    return lambda t, start, adjusted=True: table.get(t)


def test_paper_track_uses_fmp_and_yahoo_only_for_the_rest(monkeypatch):
    monkeypatch.setitem(sys.modules, "fmp_prices", types.SimpleNamespace(fmp_bars=fake_fmp({"AAA": bars(5, 7.0)})))
    asked = []

    def fake_download(tickers, **kw):
        asked.append(list(tickers))
        return pd.DataFrame({("Close", "BBB"): [3.0] * 5}, index=pd.bdate_range(end=LAST, periods=5))
    monkeypatch.setitem(sys.modules, "yfinance", types.SimpleNamespace(download=fake_download))
    closes = paper_track.get_closes(["BBB", "AAA", "AAA"], "2026-12-01")
    assert asked == [["BBB"]]  # Yahoo asked only for the ticker FMP didn't have
    assert list(closes.columns) == ["AAA", "BBB"] and closes["AAA"].iloc[-1] == 7.0 and closes["BBB"].iloc[-1] == 3.0


def test_paper_track_no_yahoo_when_fmp_has_all(monkeypatch):
    monkeypatch.setitem(sys.modules, "fmp_prices", types.SimpleNamespace(fmp_bars=fake_fmp({"AAA": bars(5)})))
    monkeypatch.setitem(sys.modules, "yfinance", None)  # importing it would fail
    assert list(paper_track.get_closes(["AAA"], "2026-12-01").columns) == ["AAA"]


def test_diamond_prices_from_fmp(monkeypatch):
    monkeypatch.setitem(sys.modules, "fmp_prices", types.SimpleNamespace(
        fmp_bars=fake_fmp({"OLD": bars(250, 12.0), "NEW": bars(60, 5.0), "TINY": bars(10)})))
    asked = []

    def fake_download(batch, **kw):
        asked.append(list(batch))
        return pd.DataFrame()  # Yahoo has nothing either
    monkeypatch.setitem(sys.modules, "yfinance", types.SimpleNamespace(download=fake_download))
    out = diamond_screen.get_prices(["OLD", "NEW", "TINY", "GONE"])
    assert asked == [["TINY", "GONE"]]  # under 20 recent days, or no FMP data: Yahoo backup only for those
    assert out["OLD"] == (12.0, str(LAST.date()), 1000.0, 11.0)  # close, date, avg volume, 52-week low
    assert out["NEW"][3] is None  # under 240 days: listed under a year
    assert set(out) == {"OLD", "NEW"}


def test_score_calls_prefers_fmp(monkeypatch):
    monkeypatch.setattr(score_calls, "fmp_bars", fake_fmp({"AAA": bars(5, 9.0)}))
    monkeypatch.setattr(score_calls.yf, "download", lambda *a, **k: (_ for _ in ()).throw(AssertionError("Yahoo used")))
    s = score_calls.download_closes("AAA", "2026-12-01")
    assert float(s.iloc[-1]) == 9.0 and len(s) == 5


def test_score_calls_falls_back_to_yahoo(monkeypatch):
    monkeypatch.setattr(score_calls, "fmp_bars", fake_fmp({}))
    monkeypatch.setattr(score_calls.yf, "download", lambda *a, **k: bars(4, 2.0))
    assert float(score_calls.download_closes("ZZZ", "2026-12-01").iloc[-1]) == 2.0

def test_diamond_skips_prices_over_a_week_old(monkeypatch):
    old = bars(250, 12.0)
    old.index = old.index - pd.offsets.BDay(10)  # FMP's newest day is two weeks back (like DV and TECH on Dec 12 2026)
    monkeypatch.setitem(sys.modules, "fmp_prices", types.SimpleNamespace(fmp_bars=fake_fmp({"STALE": old, "FRESH": bars(250, 12.0)})))
    asked = []

    def fake_download(batch, **kw):
        asked.append(list(batch))
        y = old.copy()
        y.index = y.index.tz_localize("America/New_York")  # Yahoo's dates carry a time zone
        return y  # Yahoo is just as old
    monkeypatch.setitem(sys.modules, "yfinance", types.SimpleNamespace(download=fake_download))
    out = diamond_screen.get_prices(["STALE", "FRESH"])
    assert asked == [["STALE"]]  # old FMP price is not used; Yahoo is tried
    assert set(out) == {"FRESH"}  # Yahoo is old too, so the stock is skipped

def test_diamond_old_fmp_price_replaced_by_fresh_yahoo(monkeypatch):
    old = bars(250, 12.0)
    old.index = old.index - pd.offsets.BDay(10)
    monkeypatch.setitem(sys.modules, "fmp_prices", types.SimpleNamespace(fmp_bars=fake_fmp({"STALE": old})))

    def fake_download(batch, **kw):
        y = bars(250, 15.0)
        y.index = y.index.tz_localize("America/New_York")
        return y
    monkeypatch.setitem(sys.modules, "yfinance", types.SimpleNamespace(download=fake_download))
    out = diamond_screen.get_prices(["STALE"])
    assert out["STALE"] == (15.0, str(LAST.date()), 1000.0, 14.0)

def test_cheap_outcome_uses_real_closes(monkeypatch):
    import datetime as dt
    import cheap_options
    exp = LAST.date()
    asked = {}

    def fake_fmp_bars(t, start, adjusted=True):
        asked["fmp_adjusted"] = adjusted
        return bars(5, 20.0)
    monkeypatch.setattr(cheap_options, "fmp_bars", fake_fmp_bars)
    row = {"ticker": "AAA", "expiration": str(exp), "strike": "18", "call_mid": "1", "put_mid": "1"}
    cheap_options.update_outcomes([row], exp + dt.timedelta(days=3))
    assert asked["fmp_adjusted"] is False and row["close_at_exp"] == 20.0 and row["straddle_value"] == 2.0

    class FakeTicker:
        def __init__(self, t):
            pass

        def history(self, **kw):
            asked["yahoo_auto_adjust"] = kw.get("auto_adjust", True)  # yfinance's own default is True
            return bars(5, 21.0)
    monkeypatch.setattr(cheap_options, "fmp_bars", lambda *a, **k: None)
    monkeypatch.setattr(cheap_options.yf, "Ticker", FakeTicker)
    row = {"ticker": "BBB", "expiration": str(exp), "strike": "18", "call_mid": "1", "put_mid": "1"}
    cheap_options.update_outcomes([row], exp + dt.timedelta(days=3))
    assert asked["yahoo_auto_adjust"] is False and row["close_at_exp"] == 21.0
