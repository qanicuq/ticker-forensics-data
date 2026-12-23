#!/usr/bin/env python3
"""Cheap options scanner: finds options whose IV is far below the stock's 10-, 20-, 50- and 100-day
historical volatility and low against the stock's own past year of IV (McMillan; user, 2026-12-12)."""

import csv
import json
import math
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import requests
import yfinance as yf

from fmp_prices import fmp_bars, fmp_get


def norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def bs_price(spot: float, strike: float, t: float, r: float, sigma: float, is_call: bool) -> float:
    if t <= 0 or sigma <= 0:
        return max(0.0, (spot - strike) if is_call else (strike - spot))
    d1 = (math.log(spot / strike) + (r + 0.5 * sigma * sigma) * t) / (sigma * math.sqrt(t))
    d2 = d1 - sigma * math.sqrt(t)
    if is_call:
        return spot * norm_cdf(d1) - strike * math.exp(-r * t) * norm_cdf(d2)
    else:
        return strike * math.exp(-r * t) * norm_cdf(-d2) - spot * norm_cdf(-d1)


def implied_vol(spot: float, strike: float, t: float, r: float, mid: float, is_call: bool) -> float | None:
    if t <= 0 or mid <= 0:
        return None
    low, high = 0.01, 5.00
    # Check if mid is outside the range
    price_low = bs_price(spot, strike, t, r, low, is_call)
    price_high = bs_price(spot, strike, t, r, high, is_call)
    if mid < price_low or mid > price_high:
        return None
    for _ in range(100):
        mid_sigma = (low + high) / 2.0
        price = bs_price(spot, strike, t, r, mid_sigma, is_call)
        if abs(price - mid) < 0.0001:
            return mid_sigma
        if price > mid:
            high = mid_sigma
        else:
            low = mid_sigma
    return (low + high) / 2.0


TT_API = "https://api.tastyworks.com"
_token, _token_at = None, 0.0


def tt_token():
    """Access token from the refresh-token grant. Read scope only. Renew after 10 minutes."""
    global _token, _token_at
    head = {"User-Agent": "cheap-options-scan/1.0", "Content-Type": "application/json"}
    if _token is None or time.time() - _token_at > 600:  # access tokens last 15 minutes; renew after 10
        body = json.dumps({"grant_type": "refresh_token", "refresh_token": os.environ["TT_REFRESH_TOKEN"],
                           "client_id": os.environ["TT_CLIENT_ID"], "client_secret": os.environ["TT_CLIENT_SECRET"],
                           "scope": "read"}).encode()  # read only: can never trade
        req = urllib.request.Request(TT_API + "/oauth/token", data=body, headers=head)
        _token, _token_at = json.load(urllib.request.urlopen(req, timeout=20))["access_token"], time.time()
    return _token


def tt_get(path, params):
    """GET a tastytrade path and return the parsed JSON. On HTTP 429, wait 5 seconds and retry once."""
    url = TT_API + path
    if params:
        url += "?" + "&".join(
            urllib.parse.quote(str(k), safe="") + "=" + urllib.parse.quote(str(v), safe=",")
            for k, v in params.items()
        )

    def once():
        req = urllib.request.Request(url, headers={
            "User-Agent": "cheap-options-scan/1.0",
            "Authorization": "Bearer " + tt_token(),
        })
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)

    try:
        return once()
    except urllib.error.HTTPError as e:
        if e.code == 429:
            time.sleep(5)
            return once()
        raise


def key(d, name):
    """Read a tastytrade field. Dasherized name first, then camelCase, else None."""
    if not isinstance(d, dict):
        return None
    if name in d:
        return d[name]
    parts = name.split("-")
    camel = parts[0] + "".join(p[:1].upper() + p[1:] for p in parts[1:])
    if camel in d:
        return d[camel]
    return None


def items_of(payload):
    if isinstance(payload, list):
        return payload
    if not isinstance(payload, dict):
        return []
    data = key(payload, "data")
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        items = key(data, "items")
        if isinstance(items, list):
            return items
    items = key(payload, "items")
    if isinstance(items, list):
        return items
    return []


def tt_symbol(ticker):
    return ticker.replace("-", "/")


HV_DAYS = (10, 20, 50, 100)  # McMillan's buying test: cheap against every one of these (user, 2026-12-12)
CHEAP = 0.75                 # IV at most 75% of the stock's volatility
IV_PCT_MAX = 0.25            # and tastytrade's IV percentile (past 52 weeks) at or below the 25th


def hv(closes, n):
    """Annualized close-to-close volatility over the last n daily returns, or None if too little data."""
    if len(closes) < n + 1:
        return None
    last = closes.iloc[-(n + 1):]
    v = float(np.log(last / last.shift(1)).dropna().std(ddof=1) * math.sqrt(252))
    return v if v > 0 and not math.isnan(v) else None


def iv_percentile(mitem):
    """tastytrade's IV percentile over the past 52 weeks, as a fraction 0-1, or None if missing."""
    try:
        v = float(key(mitem, "implied-volatility-percentile"))
    except (TypeError, ValueError):
        return None
    return v if 0 <= v <= 1 else None


def alert_iv_pct(r):
    """Alert text for the stock's own IV history."""
    if r["iv_pct"] is None:
        return " (IV history unknown — check)"
    return f", IV at {r['iv_pct'] * 100:.0f}th percentile of its past year"


def is_cheap(r):
    """Cheap against the lowest of the 10/20/50/100-day volatility, still cheap with the biggest 20-day move
    removed, and low against its own past year of IV (unknown IV history passes, flagged in the alert)."""
    return (r["ratio"] <= CHEAP and r["ratio_ex"] <= CHEAP
            and (r["iv_pct"] is None or r["iv_pct"] <= IV_PCT_MAX))


def get_metrics(tickers):
    """Market metrics in groups of 50. Waits half a second between groups."""
    out = {}
    for i in range(0, len(tickers), 50):
        if i:
            time.sleep(0.5)
        group = tickers[i:i + 50]
        payload = tt_get("/market-metrics", {"symbols": ",".join(group)})
        for item in items_of(payload):
            sym = key(item, "symbol")
            if sym:
                out[sym] = item
    return out


def parse_date(value):
    if value is None:
        return None
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def parse_time(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def pick_expiration(expirations, today):
    """Expiration 20 to 45 days out, closest to 30. Ties keep the earlier one."""
    best = None
    best_diff = 999
    for exp in expirations or []:
        exp_date = parse_date(key(exp, "expiration-date"))
        if exp_date is None:
            continue
        days = (exp_date - today).days
        if 20 <= days <= 45:
            diff = abs(days - 30)
            if diff < best_diff:
                best_diff = diff
                best = exp
    return best


def expirations_to_try(expirations, today):
    """The expiration closest to 30 days, then the closest monthly one as a backup when that is a different date
    (weekly options often trade too little to pass the checks). Both 20 to 45 days out (Dec 2026)."""
    first = pick_expiration(expirations, today)
    monthly = pick_expiration([e for e in expirations or [] if key(e, "expiration-type") == "Regular"], today)
    return [e for e in (first, monthly if monthly is not first else None) if e is not None]


def standard_chain(payload):
    for item in items_of(payload):
        if key(item, "option-chain-type") == "Standard":
            return item
    return None


def nearest_strike(strikes, price):
    """Strike closest to price that has both a call and a put symbol."""
    best = None
    best_diff = None
    for row in strikes or []:
        call_sym = key(row, "call")
        put_sym = key(row, "put")
        raw = key(row, "strike-price")
        if not call_sym or not put_sym or raw is None:
            continue
        try:
            strike = float(raw)
        except (TypeError, ValueError):
            continue
        diff = abs(strike - price)
        if best_diff is None or diff < best_diff:
            best_diff = diff
            best = (strike, call_sym, put_sym)
    return best


def index_quotes(payload):
    out = {}
    for item in items_of(payload):
        sym = key(item, "symbol")
        if sym:
            out[sym] = item
    return out


def find_quote(by_sym, symbol):
    if symbol in by_sym:
        return by_sym[symbol]
    compact = str(symbol).replace(" ", "")
    for sym, item in by_sym.items():
        if str(sym).replace(" ", "") == compact:
            return item
    return None


def stock_spot(item):
    bid = float(key(item, "bid") or 0)
    ask = float(key(item, "ask") or 0)
    last = float(key(item, "last") or 0)
    if bid > 0 and ask > 0:
        return (bid + ask) / 2.0
    return last


def option_mid(item):
    bid = float(key(item, "bid") or 0)
    ask = float(key(item, "ask") or 0)
    if bid <= 0 or ask <= 0:
        return None
    mid = (bid + ask) / 2.0
    if mid <= 0 or (ask - bid) / mid > 0.10:
        return None
    return mid


def row_for_strike(df, strike):
    if df is None or getattr(df, "empty", True) or "strike" not in getattr(df, "columns", []):
        return None
    match = df[(df["strike"] - strike).abs() < 0.001]
    if match.empty:
        return None
    return match.iloc[0]


def quote_stale(item, now):
    """True only when updated-at parses and is older than 30 minutes."""
    ts = parse_time(key(item, "updated-at"))
    if ts is None:
        return False
    return (now - ts).total_seconds() > 30 * 60


def fmp_history(ticker, today, ny):
    """About 6 months of daily bars from FMP (split- and dividend-adjusted, like Yahoo's history(period="6mo")),
    with today's unfinished bar from FMP's real-time quote added during a trading day, the way Yahoo includes it.
    None when FMP fails or its newest day is over a week old, so the caller uses Yahoo (Dec 2026)."""
    h = fmp_bars(ticker, today - timedelta(days=183), adjusted=True)
    if h is None or (today - h.index[-1].date()).days > 7:
        return None
    if h.index[-1].date() < today:
        q = fmp_get("quote", symbol=ticker)
        try:
            if datetime.fromtimestamp(int(q[0]["timestamp"]), ny).date() == today and float(q[0]["price"]) > 0:
                h.loc[pd.Timestamp(today)] = [float(q[0]["open"]), float(q[0]["dayHigh"]), float(q[0]["dayLow"]),
                                              float(q[0]["price"]), float(q[0].get("volume") or 0)]
        except (TypeError, KeyError, ValueError, IndexError):
            pass
    return h


def fmp_earnings_dates(ticker):
    """Past and future earnings report dates from FMP, or None when FMP has none or fails."""
    rows = fmp_get("earnings", symbol=ticker, limit=8)
    if not rows:
        return None
    try:
        return [datetime.strptime(str(r["date"])[:10], "%Y-%m-%d").date() for r in rows]
    except (KeyError, ValueError):
        return None


def earnings_check(ticker, mitem, today, tk):
    """(report dates found, unknown). tastytrade first, then FMP, then Yahoo. unknown is True when no source
    gives a next report date, or when the past month could not be checked (Dec 2026)."""
    dates = []
    earnings = key(mitem, "earnings") if mitem else None
    ed = parse_date(key(earnings, "expected-report-date"))
    # tastytrade often still shows the LAST report's date (seen Dec 12 2026: IRM Nov 5, KO Oct 27);
    # only a date from today on says anything about the next report
    if ed is not None and ed >= today:
        dates.append(ed)
    try:
        past_json = tt_get(
            "/market-metrics/historic-corporate-events/earnings-reports/"
            + urllib.parse.quote(tt_symbol(ticker), safe=""),
            {"start-date": (today - timedelta(days=31)).isoformat()},
        )
        past = [parse_date(key(ev, "occurred-date")) for ev in items_of(past_json)]
        dates += [d for d in past if d is not None and d <= today]
        past_usable = True
    except Exception:
        past_usable = False

    def next_known():
        return any(d >= today for d in dates)

    if past_usable and (next_known() or reports_near(dates, today, today)):
        return dates, False
    backup = fmp_earnings_dates(ticker) or []  # FMP first (past and future report dates)
    dates += backup
    if not backup or not next_known():  # Yahoo only when FMP has nothing, or only old dates
        try:
            ed_df = tk.get_earnings_dates(limit=8)
            backup = backup + [ts.date() for ts in ed_df.index]
            dates += backup
        except Exception:
            pass
    return dates, not next_known() or not (past_usable or backup)


def reports_near(dates, today, exp_date):
    """True when a report came out in the last 31 days or is due by expiration."""
    return any(today - timedelta(days=31) <= d <= exp_date for d in dates)


HISTORY_PATH = "screens/iv_history.csv"
HISTORY_FIELDS = ["ticker", "date", "iv", "hv20", "cheap_ratio", "time", "expiration", "alert"]


def append_history(results, now):
    """Add this scan's rows. time, expiration and alert (Y = passed every alert rule) were added Dec 2026 to compare
    the late-morning scan with the afternoon one; older rows keep them blank."""
    old = []
    if os.path.exists(HISTORY_PATH):
        with open(HISTORY_PATH, newline="") as f:
            old = list(csv.reader(f))[1:]
    with open(HISTORY_PATH, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(HISTORY_FIELDS)
        for row in old:
            writer.writerow(row + [""] * (len(HISTORY_FIELDS) - len(row)))
        for r in results:  # cheap_ratio = IV / HV20, as before
            writer.writerow([r["ticker"], now.date().isoformat(), r["iv"], r["hv20"], r["ratio20"],
                             now.strftime("%H:%M"), r["expiration"], "Y" if is_cheap(r) else ""])


def get_sp500() -> list[str]:
    url = "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/main/data/constituents.csv"
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    df = pd.read_csv(pd.io.common.StringIO(resp.text))
    symbols = df["Symbol"].astype(str).tolist()
    return [s.replace(".", "-") for s in symbols]


def get_watchlist() -> list[str]:
    path = "screens/cheap_options_watchlist.txt"
    if not os.path.exists(path):
        return []
    tickers = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                tickers.append(line.upper())
    return tickers


def get_diamond() -> list[str]:
    path = "screens/diamond_screen.json"
    if not os.path.exists(path):
        return []
    try:
        with open(path) as f:
            data = json.load(f)
        return [str(t).upper() for t in data.get("all_passing", [])]
    except Exception:
        return []


ALERTS_PATH = "screens/cheap_options_alerts.csv"
ALERT_FIELDS = ["alert_date", "ticker", "expiration", "strike", "spot", "call_mid", "put_mid",
                "iv", "hv20", "ratio", "close_at_exp", "straddle_value", "straddle_pnl_pct"]


def read_alerts() -> list[dict]:
    if not os.path.exists(ALERTS_PATH):
        return []
    with open(ALERTS_PATH, newline="") as f:
        return list(csv.DictReader(f))


def write_alerts(rows: list[dict]) -> None:
    with open(ALERTS_PATH, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=ALERT_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def fill_outcome(row: dict, close_at_exp: float) -> None:
    """Value of buying both the call and the put (a straddle), held to expiration."""
    strike = float(row["strike"])
    paid = float(row["call_mid"]) + float(row["put_mid"])
    value = abs(close_at_exp - strike)
    row["close_at_exp"] = round(close_at_exp, 2)
    row["straddle_value"] = round(value, 2)
    row["straddle_pnl_pct"] = round((value - paid) / paid * 100, 1)


def update_outcomes(rows: list[dict], today) -> None:
    for row in rows:
        if row.get("close_at_exp"):
            continue
        exp = datetime.strptime(row["expiration"], "%Y-%m-%d").date()
        if exp >= today:
            continue
        try:
            # real (not dividend-adjusted) closes, to compare with the strike; FMP first, Yahoo as the backup
            h = fmp_bars(row["ticker"], exp - timedelta(days=7), adjusted=False)
            if h is None:
                h = yf.Ticker(row["ticker"]).history(start=exp - timedelta(days=7), end=exp + timedelta(days=1),
                                                     auto_adjust=False)
            closes = h["Close"].dropna()
            closes = closes[[d.date() <= exp for d in closes.index]]
            if closes.empty:
                continue
            fill_outcome(row, float(closes.iloc[-1]))
        except Exception:
            continue


def track_record(rows: list[dict]) -> str:
    done = [float(r["straddle_pnl_pct"]) for r in rows if r.get("straddle_pnl_pct")]
    if not done:
        return f"Track record: {len(rows)} alerts logged, none expired yet."
    wins = sum(1 for p in done if p > 0)
    avg = sum(done) / len(done)
    return (f"Track record: {len(done)} finished alerts. Buying both the call and put on each "
            f"made money {wins} of {len(done)} times, average {avg:+.1f}% per alert.")


def main():
    print("Starting cheap options scan")
    sp500 = get_sp500()
    watch = get_watchlist()
    diamond = get_diamond()
    your_list = set(watch) | set(diamond)
    full = list(dict.fromkeys(sp500 + watch + diamond))  # preserve order, unique
    print(f"Universe size: {len(full)} (S&P {len(sp500)}, watch {len(watch)}, diamond {len(diamond)})")
    try:
        metrics = get_metrics([tt_symbol(t) for t in full])
    except Exception:
        metrics = {}; print("market-metrics failed; using fallbacks")

    ny = ZoneInfo("America/New_York")
    now_ny = datetime.now(ny)
    today_ny = now_ny.date()

    # Risk-free rate: FMP's 3-month Treasury yield; Yahoo's ^IRX only as the backup (Dec 2026)
    rates = fmp_get("treasury-rates", **{"from": str(today_ny - timedelta(days=10)), "to": str(today_ny)})
    try:
        rf = float(max(rates, key=lambda x: x["date"])["month3"]) / 100.0
        print(f"Risk-free rate: {rf:.4f} (FMP 3-month Treasury)")
    except (TypeError, KeyError, ValueError):
        irx_hist = yf.Ticker("^IRX").history(period="5d")
        if irx_hist.empty:
            print("Could not get risk-free rate")
            sys.exit(1)
        rf = float(irx_hist["Close"].iloc[-1]) / 100.0
        print(f"Risk-free rate: {rf:.4f} (Yahoo ^IRX backup)")

    # Market open check: SPY traded today (FMP's real-time quote; Yahoo only as the backup)
    spy_q = fmp_get("quote", symbol="SPY")
    try:
        last_spy_date = datetime.fromtimestamp(int(spy_q[0]["timestamp"]), ny).date()
    except (TypeError, KeyError, ValueError, IndexError):
        spy_hist = yf.Ticker("SPY").history(period="5d")
        if spy_hist.empty:
            print("Could not get SPY prices")
            sys.exit(1)
        last_spy_date = spy_hist.index[-1].date()
    if last_spy_date != today_ny:
        print("Market closed today, nothing to do")
        sys.exit(0)

    results = []
    errors = 0
    fails = Counter()  # why each expiration was turned down, for the run log
    monthly_used = 0
    scanned = 0

    for ticker in full:
        scanned += 1
        time.sleep(0.3)
        try:
            tk = yf.Ticker(ticker)  # Yahoo: only a backup below
            hist = fmp_history(ticker, today_ny, ny)
            if hist is None:
                hist = tk.history(period="6mo")  # about 125 trading days: enough for the 100-day volatility
            if len(hist) < 101:
                continue
            closes = hist["Close"].dropna()
            if len(closes) < 101:
                continue
            spot = float(closes.iloc[-1])
            if spot < 5.0:
                continue
            close_px = spot

            # HV20
            last21 = closes.iloc[-21:]
            log_rets = np.log(last21 / last21.shift(1)).dropna()
            if len(log_rets) < 20:
                continue
            hv20 = float(log_rets.std(ddof=1) * math.sqrt(252))
            if hv20 <= 0 or math.isnan(hv20):
                continue
            # Same HV20 with the single biggest daily move removed. If an option only looks
            # cheap because of one jump day (news, FDA, lawsuit), it is not really cheap.
            biggest = log_rets.abs().idxmax()
            hv20_ex = float(log_rets.drop(biggest).std(ddof=1) * math.sqrt(252))
            hvs = {n: hv(closes, n) for n in HV_DAYS}
            if None in hvs.values():
                continue
            hv_low = min(hvs.values())

            chain_json = tt_get(
                "/option-chains/" + urllib.parse.quote(tt_symbol(ticker), safe="") + "/nested", None)
            chain = standard_chain(chain_json)
            if chain is None:
                continue
            choices = expirations_to_try(key(chain, "expirations") or [], today_ny)
            if not choices:
                continue
            mitem = metrics.get(tt_symbol(ticker))
            report_dates, earnings_unknown = earnings_check(ticker, mitem, today_ny, tk)

            # "continue" below moves on to the backup expiration; the first one that passes every check is used
            for i, chosen in enumerate(choices):
                which = "monthly backup" if i else "closest"
                best_exp = str(key(chosen, "expiration-date"))[:10]
                exp_date = datetime.strptime(best_exp, "%Y-%m-%d").date()
                days_to_exp = (exp_date - today_ny).days
                t_years = days_to_exp / 365.0
                if reports_near(report_dates, today_ny, exp_date):
                    fails[which + ": earnings"] += 1
                    continue

                strike_hit = nearest_strike(key(chosen, "strikes") or [], close_px)
                if strike_hit is None:
                    fails[which + ": no strike"] += 1
                    continue
                atm_strike, call_sym, put_sym = strike_hit
                quotes = tt_get("/market-data/by-type", {
                    "equity": tt_symbol(ticker),
                    "equity-option": call_sym + "," + put_sym,
                })
                by_sym = index_quotes(quotes)
                eq = find_quote(by_sym, tt_symbol(ticker))
                call_q = find_quote(by_sym, call_sym)
                put_q = find_quote(by_sym, put_sym)
                if eq is None or call_q is None or put_q is None:
                    fails[which + ": no quote"] += 1
                    continue
                spot = stock_spot(eq)
                if spot < 5.0:
                    continue
                now_utc = datetime.now(timezone.utc)
                if quote_stale(eq, now_utc) or quote_stale(call_q, now_utc) or quote_stale(put_q, now_utc):
                    fails[which + ": old quote"] += 1
                    continue
                call_mid = option_mid(call_q)
                put_mid = option_mid(put_q)
                if call_mid is None or put_mid is None:
                    fails[which + ": bid/ask gap"] += 1
                    continue

                # Open interest: tastytrade's quote first; Yahoo's chain only when tastytrade gives none (Dec 2026)
                call_row = {"openInterest": key(call_q, "open-interest")}
                put_row = {"openInterest": key(put_q, "open-interest")}
                if call_row["openInterest"] is None or put_row["openInterest"] is None:
                    try:
                        ychain = tk.option_chain(best_exp)
                        call_row = row_for_strike(ychain.calls, atm_strike)
                        put_row = row_for_strike(ychain.puts, atm_strike)
                    except Exception:
                        fails[which + ": open interest"] += 1
                        continue
                    if call_row is None or put_row is None:
                        fails[which + ": open interest"] += 1
                        continue

                def open_interest(row):
                    v = row.get("openInterest", 0)
                    try:
                        f = float(v)
                    except (TypeError, ValueError):
                        return 0
                    if math.isnan(f):
                        return 0
                    return int(f)

                if open_interest(call_row) < 100 or open_interest(put_row) < 100:
                    fails[which + ": open interest"] += 1
                    continue

                # IV
                call_iv = implied_vol(spot, atm_strike, t_years, rf, call_mid, True)
                put_iv = implied_vol(spot, atm_strike, t_years, rf, put_mid, False)
                if call_iv is None or put_iv is None:
                    fails[which + ": no IV"] += 1
                    continue
                iv = (call_iv + put_iv) / 2.0
                ratio = iv / hv_low  # against the LOWEST of the 10/20/50/100-day volatility
                if ratio is None or math.isnan(ratio):
                    continue
                ratio_ex = iv / hv20_ex if hv20_ex > 0 else 999.0

                results.append({
                    "ticker": ticker,
                    "spot": round(spot, 2),
                    "expiration": best_exp,
                    "days": days_to_exp,
                    "strike": atm_strike,
                    "call_mid": round(call_mid, 2),
                    "put_mid": round(put_mid, 2),
                    "iv": round(iv, 4),
                    "hv20": round(hv20, 4),
                    "hv10": round(hvs[10], 4),
                    "hv50": round(hvs[50], 4),
                    "hv100": round(hvs[100], 4),
                    "hv_low": round(hv_low, 4),
                    "ratio20": round(iv / hv20, 4),
                    "iv_pct": iv_percentile(mitem),
                    "ratio": round(ratio, 4),
                    "ratio_ex": round(ratio_ex, 4),
                    "your_list": ticker in your_list,
                    "earnings_unknown": earnings_unknown,
                })
                monthly_used += i
                break
        except Exception as e:
            errors += 1
            # print(f"Error on {ticker}: {e}")  # keep quiet unless debugging
            continue

    print(f"Scanned: {scanned}, passed: {len(results)}, errors: {errors}")
    print(f"Listed on the monthly backup expiration: {monthly_used}")
    for reason, n in sorted(fails.items()):
        print(f"Turned down, {reason}: {n}")

    if errors > len(full) / 2:
        print(f"Too many errors: {errors}")
        sys.exit(1)

    append_history(results, now_ny)

    results_sorted = sorted(results, key=lambda x: x["ratio"])

    # Hits: is_cheap() (cheap against all four volatilities and its own IV history; one-big-day check)
    market_hits = [r for r in results_sorted if is_cheap(r)][:5]
    your_hits = [r for r in results_sorted if r["your_list"] and is_cheap(r)][:10]
    one_day_skipped = sum(1 for r in results_sorted if r["ratio"] <= CHEAP and r["ratio_ex"] > CHEAP)
    iv_pct_skipped = sum(1 for r in results_sorted if r["ratio"] <= CHEAP and r["ratio_ex"] <= CHEAP
                         and r["iv_pct"] is not None and r["iv_pct"] > IV_PCT_MAX)
    print(f"Skipped (IV high against its own past year): {iv_pct_skipped}")
    print(f"Skipped (only cheap because of one big move day): {one_day_skipped}")

    # Alert log: fill in finished alerts, then add today's real alerts (once per ticker per day)
    alert_rows = read_alerts()
    update_outcomes(alert_rows, today_ny)
    logged = {(r["alert_date"], r["ticker"]) for r in alert_rows}
    sent_today = {t for d, t in logged if d == today_ny.isoformat()}  # already on the phone from an earlier scan
    for r in market_hits + your_hits:
        seen = (today_ny.isoformat(), r["ticker"])
        if seen in logged:
            continue
        logged.add(seen)
        alert_rows.append({
            "alert_date": today_ny.isoformat(), "ticker": r["ticker"], "expiration": r["expiration"],
            "strike": r["strike"], "spot": r["spot"], "call_mid": r["call_mid"], "put_mid": r["put_mid"],
            "iv": r["iv"], "hv20": r["hv20"], "ratio": r["ratio"],  # ratio = IV / lowest of HV10/20/50/100
            "close_at_exp": "", "straddle_value": "", "straddle_pnl_pct": "",
        })
    write_alerts(alert_rows)
    record = track_record(alert_rows)
    print(record)

    # Write markdown
    md_lines = [
        f"# Cheap Options Scan",
        f"Run: {datetime.now(ny).strftime('%Y-%m-%d %H:%M %Z')}",
        "",
        "| Ticker | Spot | Exp | Days | Strike | Call | Put | IV | HV10 | HV20 | HV50 | HV100 | Ratio | IV pct | Your list | Earnings unk |",
        "|--------|------|-----|------|--------|------|-----|----|------|------|------|-------|-------|--------|-----------|--------------|",
    ]
    for r in results_sorted:
        md_lines.append(
            f"| {r['ticker']} | {r['spot']} | {r['expiration']} | {r['days']} | {r['strike']} | "
            f"{r['call_mid']} | {r['put_mid']} | {r['iv']} | {r['hv10']} | {r['hv20']} | {r['hv50']} | {r['hv100']} | "
            f"{r['ratio']} | {'' if r['iv_pct'] is None else round(r['iv_pct'] * 100)} | "
            f"{'Y' if r['your_list'] else ''} | {'Y' if r['earnings_unknown'] else ''} |"
        )
    md_lines.append("")
    md_lines.append(
        "Cheap ratio = option-implied move ÷ the LOWEST of the stock's actual moves over the last 10, 20, 50 and "
        "100 trading days (McMillan). Under 0.75 = unusually cheap. IV pct = where today's option prices sit in the "
        "stock's own past year (tastytrade; 0 = cheapest); alerts need it at 25 or below. "
        "Not advice; when you buy an option, the most you can lose is what you paid."
    )
    md_lines.append("")
    md_lines.append(
        "Alerts also need the ratio to stay under 0.75 with the stock's single biggest move day removed, "
        "so one news jump can't make an option look cheap."
    )
    md_lines.append("")
    md_lines.append(
        "Expiration = the one closest to 30 days out (20 to 45). If that one fails a check, the closest monthly "
        "expiration in the same window is tried. Earnings unk = Y means no source gave the next earnings date: "
        "check it before buying."
    )
    md_lines.append("")
    md_lines.append(record + " Full log: cheap_options_alerts.csv")
    md_lines.append("")
    md_lines.append(
        "Option prices, stock price, open interest and earnings dates: tastytrade. Price history, the 3-month "
        "Treasury rate and backup earnings dates: FMP. Yahoo only as a backup."
    )
    with open("screens/cheap_options.md", "w") as f:
        f.write("\n".join(md_lines) + "\n")

    # Each ticker goes to the phone once a day, even when both of the day's scans find it
    market_hits = [r for r in market_hits if r["ticker"] not in sent_today]
    your_hits = [r for r in your_hits if r["ticker"] not in sent_today]

    test_ping = os.environ.get("TEST_PING") == "1"
    if not market_hits and not your_hits:
        if test_ping:
            market_hits = results_sorted[:5]
            prefix = "TEST "
        else:
            print("Nothing new that is unusually cheap")
            sys.exit(0)
    else:
        prefix = ""

    # Message
    lines = []
    if market_hits:
        lines.append("Market-wide:")
        for r in market_hits:
            extra = " (earnings date unknown — check)" if r["earnings_unknown"] else ""
            extra += alert_iv_pct(r)
            lines.append(
                f"{r['ticker']} exp {r['expiration']}, ${r['strike']} strike: "
                f"call ${r['call_mid']:.2f} / put ${r['put_mid']:.2f} — "
                f"option expects {r['iv']*100:.0f}% move, stock's slowest recent pace {r['hv_low']*100:.0f}% "
                f"(lowest of 10/20/50/100 days; ratio {r['ratio']:.2f}){extra}"
            )
    if your_hits:
        lines.append("Your list:")
        for r in your_hits:
            extra = " (earnings date unknown — check)" if r["earnings_unknown"] else ""
            extra += alert_iv_pct(r)
            lines.append(
                f"{r['ticker']} exp {r['expiration']}, ${r['strike']} strike: "
                f"call ${r['call_mid']:.2f} / put ${r['put_mid']:.2f} — "
                f"option expects {r['iv']*100:.0f}% move, stock's slowest recent pace {r['hv_low']*100:.0f}% "
                f"(lowest of 10/20/50/100 days; ratio {r['ratio']:.2f}){extra}"
            )
    message = prefix + "\n".join(lines)
    with open("ntfy_message.txt", "w") as f:
        f.write(message + "\n")
    print("Wrote ntfy_message.txt")


if __name__ == "__main__":
    main()
