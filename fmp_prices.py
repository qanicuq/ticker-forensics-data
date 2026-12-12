"""Daily price bars from FMP (Financial Modeling Prep). Yahoo (yfinance) is only a backup, used by the caller when
this returns None (Dec 12 2026). The FMP key goes in a header, so it never shows in a URL, log or file."""
import os
import time

import pandas as pd
import requests

URL = "https://financialmodelingprep.com/stable/historical-price-eod/"
_last_call = [0.0]


def fmp_get(path, **params):
    """One FMP "stable" call (e.g. fmp_get("quote", symbol="SPY")): the reply list, or None when there is no key,
    FMP fails, or the reply is empty. Shares fmp_bars' pace of at most 4 calls a second (Dec 2026)."""
    key = os.environ.get("FMP_API_KEY")
    if not key:
        return None
    wait = 0.25 - (time.time() - _last_call[0])
    if wait > 0:
        time.sleep(wait)
    _last_call[0] = time.time()
    try:
        r = requests.get("https://financialmodelingprep.com/stable/" + path, params=params,
                         headers={"apikey": key}, timeout=30)
        r.raise_for_status()
        rows = r.json()
    except Exception:
        return None
    return rows if isinstance(rows, list) and rows else None


def fmp_bars(ticker, start, adjusted=True):
    """Daily bars for one ticker from `start` (YYYY-MM-DD) to the newest day: a DataFrame with columns
    Open, High, Low, Close, Volume and the dates as its index, oldest first (the same shape as one ticker from
    yf.download). adjusted=True: split- and dividend-adjusted, like yf.download(auto_adjust=True).
    adjusted=False: raw prices, like auto_adjust=False. Returns None when there is no key or FMP fails or has no data.
    At most 4 calls a second, to stay inside FMP's per-minute limit on long ticker lists."""
    key = os.environ.get("FMP_API_KEY")
    if not key:
        return None
    wait = 0.25 - (time.time() - _last_call[0])
    if wait > 0:
        time.sleep(wait)
    _last_call[0] = time.time()
    try:
        r = requests.get(URL + ("dividend-adjusted" if adjusted else "full"),
                         params={"symbol": ticker, "from": str(start)}, headers={"apikey": key}, timeout=30)
        r.raise_for_status()
        rows = r.json()
    except Exception:
        return None
    if not isinstance(rows, list) or not rows:
        return None
    names = ["adjOpen", "adjHigh", "adjLow", "adjClose"] if adjusted else ["open", "high", "low", "close"]
    try:
        df = pd.DataFrame({"Open": [x[names[0]] for x in rows], "High": [x[names[1]] for x in rows],
                           "Low": [x[names[2]] for x in rows], "Close": [x[names[3]] for x in rows],
                           "Volume": [x.get("volume") for x in rows]},
                          index=pd.DatetimeIndex([pd.Timestamp(x["date"]) for x in rows]))
    except (KeyError, TypeError, ValueError):
        return None
    df = df.dropna(subset=["Close"]).sort_index()
    return df if not df.empty else None
