"""TEMPORARY (delete after use): FMP vs Yahoo on the exact data each bot uses, plus tastytrade earnings and chain fields."""
import json, os, time, traceback, urllib.parse
from datetime import date, timedelta
import requests, yfinance as yf
import cheap_options as co

KEY = os.environ["FMP_API_KEY"]
T = date.today()
out = {}


def fmp(path, **p):
    time.sleep(0.25)
    r = requests.get("https://financialmodelingprep.com/stable/" + path, params=p, headers={"apikey": KEY}, timeout=60)
    r.raise_for_status()
    return r.json()


def section(name):
    def deco(f):
        try:
            out[name] = f()
        except Exception:
            out[name] = {"error": traceback.format_exc()[-600:].replace(KEY, "***")}
        return f
    return deco


def pct(a, b):
    return abs(a - b) / abs(b) * 100 if b else None


def cmp_series(f, y):
    common = sorted(set(f) & set(y))
    d = [pct(f[k], y[k]) for k in common]
    d = [x for x in d if x is not None]
    worst = max(common, key=lambda k: pct(f[k], y[k]) or 0) if common else None
    return {"fmp_days": len(f), "yahoo_days": len(y), "common": len(common), "max_pct": round(max(d), 4) if d else None,
            "within_0.1pct": sum(x <= 0.1 for x in d), "worst_day": worst,
            "worst_vals": (f.get(worst), y.get(worst)) if worst else None,
            "only_fmp": sorted(set(f) - set(y))[-3:], "only_yahoo": sorted(set(y) - set(f))[-3:],
            "newest_fmp": max(f) if f else None, "newest_yahoo": max(y) if y else None}


def yhist(t, period, adjust):
    h = yf.Ticker(t).history(period=period, interval="1d", auto_adjust=adjust)
    return h


@section("qld_full_vs_yahoo_chart")
def _():
    rows = fmp("historical-price-eod/full", symbol="QLD", **{"from": str(T - timedelta(days=370))})
    r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/QLD?range=1y&interval=1d",
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=30).json()["chart"]["result"][0]
    from datetime import datetime, timezone
    off = r["meta"]["gmtoffset"]; q = r["indicators"]["quote"][0]
    yo = {datetime.fromtimestamp(ts + off, timezone.utc).strftime("%Y-%m-%d"): o for ts, o in zip(r["timestamp"], q["open"]) if o}
    yc = {datetime.fromtimestamp(ts + off, timezone.utc).strftime("%Y-%m-%d"): c for ts, c in zip(r["timestamp"], q["close"]) if c}
    return {"open": cmp_series({x["date"]: x["open"] for x in rows}, yo),
            "close": cmp_series({x["date"]: x["close"] for x in rows}, yc)}


@section("split_check_NVDA_2024_06")
def _():
    a = fmp("historical-price-eod/full", symbol="NVDA", **{"from": "2024-06-05", "to": "2024-06-12"})
    b = fmp("historical-price-eod/non-split-adjusted", symbol="NVDA", **{"from": "2024-06-05", "to": "2024-06-12"})
    return {"full": [(x["date"], x["close"]) for x in a], "non_split": [(x["date"], x.get("adjClose")) for x in b]}


@section("wheel_3y_raw_closes_and_dividends")
def _():
    res = {}
    for t in ["SPY", "QQQ", "AAPL", "MSFT"]:
        rows = fmp("historical-price-eod/full", symbol=t, **{"from": str(T - timedelta(days=3 * 366))})
        h = yhist(t, "3y", False)
        y = {str(i.date()): float(c) for i, c in h["Close"].items()}
        fd = fmp("dividends", symbol=t, limit=20)
        ydiv = {str(i.date()): round(float(v), 4) for i, v in yf.Ticker(t).dividends.items() if i.date() >= T - timedelta(days=3 * 366)}
        fdiv = {x["date"]: round(float(x["dividend"]), 4) for x in fd if x["date"] >= str(T - timedelta(days=3 * 366))}
        cal = yf.Ticker(t).calendar or {}
        fe = fmp("earnings", symbol=t, limit=6)
        res[t] = {"closes": cmp_series({x["date"]: x["close"] for x in rows}, y),
                  "oldest_fmp": min(x["date"] for x in rows),
                  "div_same": fdiv == ydiv, "div_only_fmp": {k: v for k, v in fdiv.items() if ydiv.get(k) != v},
                  "div_only_yahoo": {k: v for k, v in ydiv.items() if fdiv.get(k) != v},
                  "next_div_fmp": [x for x in fd if x["date"] >= str(T)][:2],
                  "yahoo_cal": {k: str(v) for k, v in cal.items() if "Date" in k},
                  "fmp_earnings_future": [x["date"] for x in fe if x["date"] >= str(T)]}
    return res


@section("trigger_tickers_adjusted_1y_and_earnings")
def _():
    res = {}
    names = []
    for t in ["SMP", "IRM", "IBIT", "OLN", "NBIS", "CRWV", "KO", "AAPL"]:
        rows = fmp("historical-price-eod/dividend-adjusted", symbol=t, **{"from": str(T - timedelta(days=366))})
        h = yhist(t, "1y", True)
        r = {}
        for fk, yk in (("adjClose", "Close"), ("adjHigh", "High"), ("adjLow", "Low")):
            r[yk] = cmp_series({x["date"]: x[fk] for x in rows}, {str(i.date()): float(v) for i, v in h[yk].items()})
        vol = cmp_series({x["date"]: x["volume"] for x in rows}, {str(i.date()): float(v) for i, v in h["Volume"].items()})
        r["Volume_max_pct"] = vol["max_pct"]; r["Volume_within_0.1"] = vol["within_0.1pct"]; r["Volume_common"] = vol["common"]
        fe = fmp("earnings", symbol=t, limit=6)
        try:
            ed = yf.Ticker(t).get_earnings_dates(limit=4)
            yed = [str(i) for i in ed.index] if ed is not None else None
        except Exception as e:
            yed = f"err {type(e).__name__}"
        r["fmp_next_earnings"] = [x["date"] for x in fe if x["date"] >= str(T)]
        r["yahoo_earnings_dates"] = yed
        q = fmp("quote", symbol=t)[0]
        r["fmp_quote"] = {k: q.get(k) for k in ("price", "open", "dayHigh", "dayLow", "volume", "timestamp")}
        res[t] = r
        names.append(co.tt_symbol(t))
    m = co.tt_get("/market-metrics", {"symbols": ",".join(names + ["NKE", "MU", "ORCL"])})
    res["tasty_earnings"] = {co.key(i, "symbol"): co.key(i, "earnings") for i in co.items_of(m)}
    return res


@section("irx_vs_treasury_3m")
def _():
    y = yf.Ticker("^IRX").history(period="10d")["Close"]
    f = fmp("treasury-rates", **{"from": str(T - timedelta(days=14)), "to": str(T)})
    return {"yahoo_irx": {str(i.date()): round(float(v), 3) for i, v in y.items()},
            "fmp_month3": {x["date"]: x["month3"] for x in f}}


@section("tasty_chain_fields")
def _():
    ch = co.tt_get("/option-chains/AAPL/nested", None)
    item = co.items_of(ch)[0]
    exps = co.key(item, "expirations")
    e = next(x for x in exps if 25 <= int(co.key(x, "days-to-expiration")) <= 45)
    strikes = co.key(e, "strikes")
    puts = [co.key(s, "put") for s in strikes]
    q = co.tt_get("/market-data/by-type", {"equity-option": ",".join(puts[:100])})
    its = co.items_of(q)
    q2 = co.tt_get("/market-data/by-type", {"equity-option": ",".join(puts[:250])}) if len(puts) > 100 else None
    yexp = co.key(e, "expiration-date")
    ych = yf.Ticker("AAPL").option_chain(yexp).puts
    return {"exp_keys": list(e.keys()), "strike_keys": list(strikes[0].keys()), "n_strikes": len(strikes),
            "exp": yexp, "dte": co.key(e, "days-to-expiration"), "n_quotes_100": len(its),
            "n_quotes_over_100": (len(co.items_of(q2)) if q2 else None),
            "quote_item": its[len(its) // 2] if its else None, "yahoo_cols": list(ych.columns),
            "yahoo_rows": len(ych)}


os.makedirs("probe_out", exist_ok=True)
s = json.dumps(out, indent=1, default=str).replace(KEY, "***")
open("probe_out/fmp_compare.json", "w").write(s)
print(s[:3000])
