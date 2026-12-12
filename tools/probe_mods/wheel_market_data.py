"""FMP (stock prices, earnings, dividends) and tastytrade (option chains and quotes) for the paper bot and the
screener. Yahoo is only the backup: every function here returns None when its source has no key, fails, or has
stale data, and the caller then asks Yahoo (Dec 2026). Keys go in headers, never in a URL, log or file.
tastytrade is used read-only: the token asks for the "read" scope, so it can never place a trade."""
import os
import time
import urllib.parse
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import requests

NY = ZoneInfo("America/New_York")
FMP = "https://financialmodelingprep.com/stable/"
TT = "https://api.tastyworks.com"
_cache = {}


def fmp(path, **params):
    """FMP list reply, or None (no key, HTTP error, or empty)."""
    key = os.environ.get("FMP_API_KEY")
    if not key:
        return None
    try:
        r = requests.get(FMP + path, params=params, headers={"apikey": key}, timeout=30)
        if r.status_code != 200:
            print(f"FMP {path}: HTTP {r.status_code}; using Yahoo")
            return None
        rows = r.json()
    except Exception as e:
        print(f"FMP {path} failed ({type(e).__name__}); using Yahoo")
        return None
    return rows if isinstance(rows, list) and rows else None


def daily_closes(t, today):
    """[(date, close)] oldest first for about 3 years, split-adjusted but not dividend-adjusted (like Yahoo's
    history with auto_adjust=False). During a trading day the newest entry is today's live price from FMP's quote,
    the way Yahoo's history includes today's unfinished bar. None if FMP's newest day is over a week old."""
    rows = fmp("historical-price-eod/full", symbol=t, **{"from": str(today - timedelta(days=3 * 366))})
    if not rows:
        return None
    try:
        hist = sorted((date.fromisoformat(str(x["date"])[:10]), float(x["close"])) for x in rows if x.get("close"))
    except (KeyError, TypeError, ValueError):
        return None
    if not hist or (today - hist[-1][0]).days > 7:
        return None
    if hist[-1][0] < today:
        q = fmp("quote", symbol=t)
        try:
            qd = datetime.fromtimestamp(int(q[0]["timestamp"]), NY).date()
            px = float(q[0]["price"])
        except (TypeError, KeyError, ValueError, IndexError):
            qd, px = None, 0.0
        if qd == today and px > 0:
            hist.append((today, px))
    return hist


def quote_price(t):
    """FMP's live price, or None."""
    q = fmp("quote", symbol=t)
    try:
        p = float(q[0]["price"])
    except (TypeError, KeyError, ValueError, IndexError):
        return None
    return p if p > 0 else None


def next_earnings(t, today):
    """Next earnings date on or after today from FMP, or None (not listed, or FMP failed)."""
    rows = fmp("earnings", symbol=t, limit=8)
    if not rows:
        return None
    try:
        future = sorted(date.fromisoformat(str(x["date"])[:10]) for x in rows if str(x["date"])[:10] >= str(today))
    except (KeyError, ValueError):
        return None
    return future[0] if future else None


def dividends(t):
    """[(ex-dividend date, split-adjusted amount per share)] from FMP, newest first, or None if FMP failed.
    An empty list means FMP answered and the stock pays no dividends."""
    key = os.environ.get("FMP_API_KEY")
    if not key:
        return None
    try:
        r = requests.get(FMP + "dividends", params={"symbol": t, "limit": 40}, headers={"apikey": key}, timeout=30)
        if r.status_code != 200:
            print(f"FMP dividends: HTTP {r.status_code}; using Yahoo")
            return None
        rows = r.json()
        return [(date.fromisoformat(str(x["date"])[:10]), float(x["adjDividend"])) for x in rows]
    except Exception as e:
        print(f"FMP dividends failed ({type(e).__name__}); using Yahoo")
        return None


# ---------------------------------------------------------------- tastytrade (options)
def _token():
    if "tt_token" in _cache and time.time() - _cache["tt_at"] < 600:  # tokens last 15 minutes; renew after 10
        return _cache["tt_token"]
    cid, sec, ref = (os.environ.get(k) for k in ("TT_CLIENT_ID", "TT_CLIENT_SECRET", "TT_REFRESH_TOKEN"))
    if not (cid and sec and ref):
        return None
    try:
        r = requests.post(TT + "/oauth/token", timeout=20, headers={"User-Agent": "wheel-bot/1.0"}, json={
            "grant_type": "refresh_token", "refresh_token": ref, "client_id": cid, "client_secret": sec,
            "scope": "read"})  # read only: can never trade
        if r.status_code != 200:
            print(f"tastytrade sign-in: HTTP {r.status_code}; using Yahoo")
            return None
        _cache["tt_token"], _cache["tt_at"] = r.json()["access_token"], time.time()
        return _cache["tt_token"]
    except Exception as e:
        print(f"tastytrade sign-in failed ({type(e).__name__}); using Yahoo")
        return None


def _tt_get(path, params=None):
    tok = _token()
    if not tok:
        return None
    try:
        r = requests.get(TT + path, params=params, timeout=30,
                         headers={"User-Agent": "wheel-bot/1.0", "Authorization": "Bearer " + tok})
        if r.status_code != 200:
            print(f"tastytrade {path}: HTTP {r.status_code}; using Yahoo")
            return None
        return r.json().get("data") or None
    except Exception as e:
        print(f"tastytrade {path} failed ({type(e).__name__}); using Yahoo")
        return None


def _nested_chain(t):
    """{expiration date: [(strike, call symbol, put symbol)]} for the ticker's standard chain, or None."""
    if ("chain", t) not in _cache:
        data = _tt_get(f"/option-chains/{t}/nested")
        out = None
        items = data.get("items") if isinstance(data, dict) else None
        if items:
            item = next((i for i in items if i.get("root-symbol") == t), items[0])
            out = {}
            for e in item.get("expirations") or []:
                try:
                    exp = date.fromisoformat(e["expiration-date"])
                    out[exp] = [(float(s["strike-price"]), s["call"], s["put"]) for s in e.get("strikes") or []]
                except (KeyError, TypeError, ValueError):
                    continue
            out = out or None
        _cache[("chain", t)] = out
    return _cache[("chain", t)]


def expirations(t):
    ch = _nested_chain(t)
    return sorted(ch) if ch else None


def chain(t, exp, kind):
    """[{symbol, strike, bid, ask, iv}] with live tastytrade quotes, or None. The symbol has its spaces removed,
    so it matches Yahoo's contract symbols (e.g. AAPL270108P00380000)."""
    ch = _nested_chain(t)
    if not ch or exp not in ch:
        return None
    syms = {(c if kind == "call" else p): k for k, c, p in ch[exp]}
    out, names = [], list(syms)
    for i in range(0, len(names), 100):
        # commas left unencoded, as the Cheap Options Scan sends them to tastytrade
        query = "equity-option=" + ",".join(urllib.parse.quote(n, safe="") for n in names[i:i + 100])
        data = _tt_get("/market-data/by-type", query)
        if not isinstance(data, dict):
            return None
        for q in data.get("items") or []:
            s = q.get("symbol")
            if s not in syms:
                continue
            try:
                out.append({"symbol": s.replace(" ", ""), "strike": syms[s], "bid": float(q.get("bid") or 0),
                            "ask": float(q.get("ask") or 0), "iv": float(q.get("volatility") or 0)})
            except (TypeError, ValueError):
                continue
    return sorted(out, key=lambda q: q["strike"]) or None
