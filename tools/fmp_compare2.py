"""TEMPORARY (delete after use): live checks of the new FMP/tastytrade code against Yahoo."""
import json, os, sys, traceback, urllib.parse
from datetime import date, timedelta
import yfinance as yf
sys.path.insert(0, "tools/probe_mods")
import cheap_options as co
import wheel_market_data as wmd
import ta_common

KEY = os.environ["FMP_API_KEY"]
T = date.today()
out = {}


def section(name):
    def deco(f):
        try:
            out[name] = f()
        except Exception:
            out[name] = {"error": traceback.format_exc()[-800:].replace(KEY, "***")}
        return f
    return deco


@section("open_interest_tasty_vs_yahoo")
def _():
    rows, names = [], ["AAPL", "MSFT", "JPM", "XOM", "KO", "PFE", "INTC", "F", "T", "WMT", "DIS", "BAC", "CSCO",
                       "MRK", "CVX", "PEP", "NKE", "MU", "ORCL", "AMD", "SBUX", "CAT", "GE", "UBER", "PYPL"]
    for t in names:
        try:
            ch = co.standard_chain(co.tt_get("/option-chains/" + t + "/nested", None))
            e = co.pick_expiration(co.key(ch, "expirations"), T)
            exp = str(co.key(e, "expiration-date"))[:10]
            spot = float(yf.Ticker(t).history(period="5d")["Close"].iloc[-1])
            k, cs, ps = co.nearest_strike(co.key(e, "strikes"), spot)
            q = co.index_quotes(co.tt_get("/market-data/by-type", {"equity-option": cs + "," + ps}))
            yc = yf.Ticker(t).option_chain(exp)
            ycr, ypr = co.row_for_strike(yc.calls, k), co.row_for_strike(yc.puts, k)
            rows.append({"t": t, "exp": exp, "k": k,
                         "tt_call_oi": co.key(co.find_quote(q, cs), "open-interest"),
                         "y_call_oi": None if ycr is None else ycr.get("openInterest"),
                         "tt_put_oi": co.key(co.find_quote(q, ps), "open-interest"),
                         "y_put_oi": None if ypr is None else ypr.get("openInterest")})
        except Exception as ex:
            rows.append({"t": t, "err": f"{type(ex).__name__}: {ex}"[:150]})
    return rows


@section("wheel_market_data_vs_yahoo")
def _():
    res = {}
    for t in ["SPY", "QQQ", "AAPL", "MSFT"]:
        h = wmd.daily_closes(t, T)
        yh = yf.Ticker(t).history(period="3y", interval="1d", auto_adjust=False)
        y = [(i.date(), float(c)) for i, c in yh["Close"].items()]
        fe = wmd.expirations(t)
        ye = [date.fromisoformat(e) for e in yf.Ticker(t).options]
        target = next(e for e in fe if 25 <= (e - T).days <= 45)
        fc = wmd.chain(t, target, "put")
        yc = yf.Ticker(t).option_chain(target.isoformat()).puts
        ymap = {float(r.strike): (float(r.bid or 0), float(r.ask or 0), float(r.impliedVolatility or 0), r.contractSymbol)
                for r in yc.itertuples()}
        common = [q for q in fc if q["strike"] in ymap]
        near = sorted(common, key=lambda q: abs(q["strike"] - h[-1][1]))[:5]
        res[t] = {"fmp_len": len(h), "yahoo_len": len(y), "fmp_last": h[-1], "yahoo_last": y[-1],
                  "fmp_first": h[0], "yahoo_first": y[0],
                  "exp_tt": len(fe), "exp_y": len(ye), "exp_only_tt": [str(e) for e in sorted(set(fe) - set(ye))][:6],
                  "exp_only_y": [str(e) for e in sorted(set(ye) - set(fe))][:6], "target": str(target),
                  "tt_puts": len(fc), "y_puts": len(yc), "same_strikes": len(common),
                  "symbols_match": all(ymap[q["strike"]][3] == q["symbol"] for q in common),
                  "near_spot": [{"k": q["strike"], "tt": (q["bid"], q["ask"], round(q["iv"], 4)),
                                 "y": tuple(round(v, 4) for v in ymap[q["strike"]][:3])} for q in near],
                  "next_earnings": str(wmd.next_earnings(t, T)), "divs": [(str(d), a) for d, a in (wmd.dividends(t) or [])[:3]]}
    return res


@section("trigger_alerts_common_vs_yahoo")
def _():
    res = {}
    for t in ["SMP", "IRM", "OLN", "NBIS", "AAPL"]:
        ta_common._fmp_quotes.clear()
        fh = ta_common.get_daily_bars(t, "1y")
        yh = yf.Ticker(t).history(period="1y", interval="1d")
        fr, yr = ta_common.compute_refs(fh), ta_common.compute_refs(yh)
        res[t] = {"len": (len(fh), len(yh)), "last_idx": (str(fh.index[-1]), str(yh.index[-1])),
                  "refs_max_pct_diff": round(max(abs(fr[k] - yr[k]) / yr[k] * 100 for k in yr), 4),
                  "rsi": (round(ta_common.wilder_rsi(fh["Close"].tolist()), 2), round(ta_common.wilder_rsi(yh["Close"].tolist()), 2)),
                  "last_price_fmp": ta_common.last_price(t),
                  "high_low_fmp": ta_common.high_low_since(t, None),
                  "earnings": str(ta_common.next_earnings_info(t, T))}
    return res


@section("cheap_options_history_vs_yahoo")
def _():
    ny = co.ZoneInfo("America/New_York")
    res = {}
    for t in ["AAPL", "KO", "JPM"]:
        f = co.fmp_history(t, T, ny)
        y = yf.Ticker(t).history(period="6mo")
        fc, yc = f["Close"].dropna(), y["Close"].dropna()
        res[t] = {"len": (len(fc), len(yc)), "hv": {n: (round(co.hv(fc, n), 5), round(co.hv(yc, n), 5)) for n in co.HV_DAYS},
                  "last": (float(fc.iloc[-1]), float(yc.iloc[-1])), "earn": [str(d) for d in co.fmp_earnings_dates(t)][:4]}
    return res


os.makedirs("probe_out", exist_ok=True)
s = json.dumps(out, indent=1, default=str).replace(KEY, "***")
open("probe_out/fmp_compare2.json", "w").write(s)
print(s[:2000])
