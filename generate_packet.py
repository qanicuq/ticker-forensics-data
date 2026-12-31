#!/usr/bin/env python3
"""Generate compact Ticker Forensics data packet for one ticker."""
import json
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

TICKER = sys.argv[1].upper() if len(sys.argv) > 1 else "AAPL"
OUT_DIR = Path("packets")
OUT_DIR.mkdir(exist_ok=True)
OUT_PATH = OUT_DIR / f"{TICKER}.json"

packet = {
    "ticker": TICKER,
    "generated_utc": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
    "price_source": "yfinance (unofficial)",
    "fundamentals": {},
    "filings": [],
    "technicals": {},
    "macro": {},
    "crypto": None,
    "fx": None,
    "cross_check": {"matches": [], "mismatches": []},
    "errors": [],
    "notes": [],
}
FEED = "yfinance"  # where the price, market cap, P/E and revenue being checked came from: "fmp", or "yfinance" as the backup

def round2(v):
    try:
        return round(float(v), 2) if v is not None and not pd.isna(v) else None
    except Exception:
        return None

def pct_diff(a, b):
    if a is None or b is None or b == 0:
        return None
    return abs(a - b) / abs(b) * 100

def yf_last_4_quarters(row):
    """(newest 4 quarterly values, None), or (None, reason) when they skip a quarter. yfinance can leave a quarter
    blank: DLR Nov 29 2026 had no Jun 30 2026 revenue, so the old .dropna().head(4) added Sep 2026 + Mar 2026 +
    Dec 2025 + Sep 2025 = $6,749,496K against the real $7,096,302K (a false 4.89% gap). Same 300-day rule as SEC's side.
    Fewer than 4 quarters: returned as they are (the caller reports it)."""
    s = row.dropna()
    s = s[sorted(s.index, key=pd.Timestamp, reverse=True)].head(4)
    vals = [round2(v) for v in s.tolist()]
    if len(vals) < 4:
        return vals, None
    dates = [pd.Timestamp(d) for d in s.index]
    if (dates[0] - dates[-1]).days > 300:
        return None, "skips a quarter (" + ", ".join(str(d.date()) for d in dates) + ")"
    return vals, None

def yahoo_pe(info):
    """Yahoo's P/E worked out from Yahoo's own current price and 12-month EPS (trailingEps), so it always uses the
    current price even if Yahoo's ready-made trailingPE lags it.
    Not the cause of the JBL Nov 28 2026 gap: Yahoo's trailingEps was $10.08 vs SEC's $9.75 ($235.91 / $10.08 = 23.4
    vs $235.91 / $9.75 = 24.2), an EPS-source difference that the 5% P/E limit in compare_field handles.
    Falls back to trailingPE when the price or EPS is missing, not a number, or not above zero."""
    price = info.get("currentPrice") or info.get("regularMarketPrice")
    try:
        price, eps = float(price), float(info.get("trailingEps"))
    except (TypeError, ValueError):
        return round2(info.get("trailingPE"))
    if price > 0 and eps > 0:
        return round2(price / eps)
    return round2(info.get("trailingPE"))

def yahoo_quarterly_pe(price, eps_row):
    """Backup Yahoo P/E for when Yahoo's quote data gives no usable P/E: trailingEps missing or not above zero, and no
    trailingPE (SHOE, Nov 25 and Nov 30 2026: trailingEps missing then -0.1, trailingPE missing, so the P/E check logged
    "cross_check missing pe" while Webull's 12-month EPS $0.8824 and SEC's agreed). P/E = Yahoo's current price / the sum of Yahoo's own last 4 quarterly
    diluted EPS, so the check stays Yahoo vs SEC. Adding 4 per-share quarters can differ a little from a 12-month total
    (LEU Nov 29 2026); the 5% P/E limit covers that. Returns (P/E, 12-month EPS), or (None, None) when the price is
    missing or not above zero, the 4 quarters are fewer than 4 or skip a quarter, or their total is not above zero."""
    try:
        price = float(price)
    except (TypeError, ValueError):
        return None, None
    if eps_row is None or not price > 0:
        return None, None
    vals, gap = yf_last_4_quarters(eps_row)
    if gap or vals is None or len(vals) < 4 or any(v is None for v in vals):
        return None, None
    eps = sum(vals)
    if not eps > 0:
        return None, None
    return round2(price / eps), round(eps, 4)

def fmp_get(path):
    """One call to FMP's "stable" API. The key goes in a header, so it never shows in a URL, log or packet."""
    import requests
    r = requests.get(f"https://financialmodelingprep.com/stable/{path}",
                     headers={"apikey": os.environ.get("FMP_API_KEY", "")}, timeout=30)
    r.raise_for_status()
    return r.json()

def fmp_values(quote, profile, income, eod):
    """The figures the cross-check uses, from FMP's quote, profile, quarterly income statements and dividend-adjusted
    daily prices. Tested Dec 12 2026 on SHOE, VECO, JBL: price and market cap matched Webull, quarterly EPS and revenue
    matched SEC filings. FMP's quote has no P/E or EPS, and FMP's ready-made 12-month P/E was 6% below Webull's on VECO
    (90.95 vs 97.07), so the P/E is worked out the same way as yahoo_quarterly_pe: price / last 4 quarterly diluted EPS.
    FMP's operating income is its own gross profit minus expenses (VECO Mar 2026: +$1.2M vs SEC -$2.7M), so it is
    not used. Raises ValueError when the price, the price history or the income statements are missing."""
    price = quote.get("price")
    if not price or not eod or not income:
        raise ValueError("FMP gave no price, price history or income statements")
    prices = pd.DataFrame([{"date": pd.Timestamp(d["date"]), "open": d.get("adjOpen"), "high": d.get("adjHigh"),
                            "low": d.get("adjLow"), "close": d.get("adjClose"), "volume": d.get("volume")} for d in eod])
    prices = prices.dropna(subset=["close"]).sort_values("date").reset_index(drop=True)
    dates = [pd.Timestamp(q["date"]) for q in income]
    rev, gap = yf_last_4_quarters(pd.Series([q.get("revenue") for q in income], index=dates, dtype="float64"))
    pe, eps = yahoo_quarterly_pe(price, pd.Series([q.get("epsDiluted") for q in income], index=dates, dtype="float64"))
    return {"prices": prices, "last_close": float(prices["close"].iloc[-1]), "quote_price": price,
            "market_cap": round2(quote.get("marketCap")), "pe": pe, "eps_4q": eps, "revenue_4q": rev,
            "revenue_gap": gap, "name": profile.get("companyName"), "currency": income[0].get("reportedCurrency")}

# ---------- 1. edgartools ----------
try:
    from edgar import Company, set_identity
    email = os.environ.get("SEC_IDENTITY_EMAIL", "user@example.com")
    set_identity(f"qanicuq <{email}>")
    company = Company(TICKER)
    financials = company.get_financials()
    if financials is None:  # no 10-K yet (e.g. a recent IPO such as SPCX): skip these, keep the filings below
        packet["notes"].append("edgartools: no annual report (10-K) on file yet, so its fundamentals are skipped")
    else:
        packet["fundamentals"] = {
            "revenue": round2(financials.get_revenue()),
            "net_income": round2(financials.get_net_income()),
            "eps": round2(financials.get_eps()) if hasattr(financials, "get_eps") else None,
            "total_debt": round2(financials.get_total_debt()) if hasattr(financials, "get_total_debt") else None,
            "cash": round2(financials.get_cash()) if hasattr(financials, "get_cash") else None,
            "free_cash_flow": round2(financials.get_free_cash_flow()) if hasattr(financials, "get_free_cash_flow") else None,
            "shares_outstanding": round2(financials.get_shares_outstanding()) if hasattr(financials, "get_shares_outstanding") else None,
            "note": "latest available from 10-K/10-Q via edgartools",
        }
    filings = company.get_filings()[:5]
    packet["filings"] = [
        {
            "form": f.form,
            "date": str(f.filing_date),
            "url": f.filing_url if hasattr(f, "filing_url") else f"https://www.sec.gov/Archives/edgar/data/{f.cik}/{f.accession_number.replace('-', '')}/{f.accession_number}-index.html",
        }
        for f in filings
    ]
except Exception as e:
    packet["errors"].append(f"edgartools: {type(e).__name__}: {str(e)[:120]}")

# ---------- 2. Price + technicals: FMP first, Yahoo (yfinance) only as a backup (Dec 12 2026) ----------
prices = None
last_close = None
yf_market_cap = None
quote_price = None
yf_pe = None
yf_revenue_4q = None
yf_revenue_ttm = None  # Yahoo's own 12-month revenue, used only when its quarterly table has a hole (DLR Nov 29 2026)
company_name = TICKER
fmp = None
if os.environ.get("FMP_API_KEY"):
    try:
        fmp_start = datetime.utcnow().date() - timedelta(days=365)
        fmp = fmp_values(fmp_get(f"quote?symbol={TICKER}")[0], fmp_get(f"profile?symbol={TICKER}")[0],
                         fmp_get(f"income-statement?symbol={TICKER}&period=quarter&limit=4"),
                         fmp_get(f"historical-price-eod/dividend-adjusted?symbol={TICKER}&from={fmp_start}"))
    except Exception as e:
        packet["notes"].append(f"FMP failed ({type(e).__name__}: {str(e)[:120]}), so Yahoo (yfinance) was used as the backup")
else:
    packet["notes"].append("no FMP_API_KEY, so Yahoo (yfinance) was used as the backup")
if fmp:
    FEED = "fmp"
    packet["price_source"] = "FMP (Financial Modeling Prep)"
    prices, last_close, quote_price = fmp["prices"], fmp["last_close"], fmp["quote_price"]
    yf_market_cap, yf_pe, yf_revenue_4q = fmp["market_cap"], fmp["pe"], fmp["revenue_4q"]
    company_name = fmp["name"] or TICKER
    packet["cross_check"]["matches"].append({"field": "last_price", "source": "FMP", "value": round2(last_close)})
    packet["cross_check"]["matches"].append({"field": "check_price", "source": "FMP quote", "value": round2(quote_price)})
    if fmp["pe"] is not None:
        packet["notes"].append(f"FMP's P/E worked out as ${quote_price} / its last 4 quarterly diluted EPS "
                               f"(total ${fmp['eps_4q']:.4f}) = {yf_pe}.")
    if fmp["revenue_gap"]:
        packet["notes"].append(f"FMP's quarterly revenue {fmp['revenue_gap']}, so the revenue check was skipped.")
    fin_cur = fmp["currency"]
    if fin_cur and fin_cur != "USD":
        try:
            fx = fmp_get(f"quote?symbol={fin_cur}USD")[0]
            packet["fx"] = {"currency": fin_cur, "usd_per_unit": round(float(fx["price"]), 6),
                            "date": datetime.utcfromtimestamp(fx["timestamp"]).strftime("%Y-%m-%d"), "source": "FMP"}
        except Exception as e:
            packet["errors"].append(f"fx: no {fin_cur}USD rate from FMP: {type(e).__name__}")
else:
    try:
        import yfinance as yf
        end = datetime.utcnow().date()
        start = end - timedelta(days=365)
        # end is exclusive: +1 day keeps today's bar, so last_close matches the price yfinance's P/E and market cap use
        # (HOPE Nov 10 2026: yesterday's $13.36 vs today's $13.24 put the P/E check 2.8% apart instead of 1.9%)
        raw = yf.download(TICKER, start=str(start), end=str(end + timedelta(days=1)), progress=False, auto_adjust=True)
        if raw is not None and not raw.empty:
            if isinstance(raw.columns, pd.MultiIndex):
                raw.columns = raw.columns.get_level_values(0)
            prices = raw.reset_index()
            prices.columns = [str(c).lower() for c in prices.columns]
            prices = prices.dropna(subset=["close"]).reset_index(drop=True)  # yfinance can return a blank last row
            last_close = float(prices["close"].iloc[-1])
            packet["cross_check"]["matches"].append({"field": "last_price", "source": "yfinance", "value": round2(last_close)})
        t = yf.Ticker(TICKER)
        info = t.info or {}
        company_name = info.get("shortName") or info.get("longName") or TICKER
        yf_market_cap = round2(info.get("marketCap"))
        yf_pe = yahoo_pe(info)  # current price / trailingEps, so a lagging trailingPE can't cause a false gap
        # the price yfinance used for marketCap and trailingPE; the SEC checks use it too, because the daily history can
        # lag a day after the close (IMXI Nov 11 2026: history ended at Nov 10's $6.50, the quote was $6.89, so market cap
        # and P/E looked 6% apart with share counts and EPS matching)
        quote_price = info.get("currentPrice") or info.get("regularMarketPrice")
        if quote_price:
            packet["cross_check"]["matches"].append({"field": "check_price", "source": "yfinance quote", "value": round2(quote_price)})
        # foreign filers (ADRs) report in their home currency; the engine converts to US dollars with this rate
        fin_cur = info.get("financialCurrency")
        if fin_cur and fin_cur != "USD":
            try:
                fx_close = yf.Ticker(f"{fin_cur}USD=X").history(period="5d")["Close"].dropna()
                packet["fx"] = {"currency": fin_cur, "usd_per_unit": round(float(fx_close.iloc[-1]), 6),
                                "date": str(fx_close.index[-1].date()), "source": "yfinance"}
            except Exception as e:
                packet["errors"].append(f"fx: no {fin_cur}USD rate: {type(e).__name__}")
        try:
            q_income = t.quarterly_income_stmt
            if q_income is not None and not q_income.empty:
                rev_row = next((r for r in q_income.index if str(r).lower() == "total revenue"), None)
                if rev_row:
                    yf_revenue_4q, yf_gap = yf_last_4_quarters(q_income.loc[rev_row])
                    if yf_gap:
                        yf_revenue_ttm = round2(info.get("totalRevenue"))
                        packet["notes"].append(f"yfinance's quarterly revenue {yf_gap}, so its 4 quarters were not added up; "
                                               + (f"used Yahoo's own 12-month revenue ({yf_revenue_ttm:,.0f}) instead."
                                                  if yf_revenue_ttm else "Yahoo gave no 12-month revenue either, so this check was skipped."))
                if yf_pe is None:
                    eps_row = next((r for r in q_income.index if str(r).lower() == "diluted eps"), None)
                    yf_pe_q, yf_eps_q = yahoo_quarterly_pe(quote_price, q_income.loc[eps_row] if eps_row is not None else None)
                    if yf_pe_q is not None:
                        yf_pe = yf_pe_q
                        packet["notes"].append(f"Yahoo's quote data gave no usable P/E (no 12-month EPS above zero and no ready-made P/E), "
                                               f"so Yahoo's P/E was worked out from "
                                               f"its last 4 quarterly diluted EPS (total ${yf_eps_q:.4f}): "
                                               f"${quote_price} / ${yf_eps_q:.4f} = {yf_pe_q}.")
        except Exception:
            pass
    except Exception as e:
        packet["errors"].append(f"yfinance: {type(e).__name__}: {str(e)[:120]}")

# Technicals with pandas-ta-classic
try:
    if prices is not None and len(prices) > 200:
        import pandas_ta_classic as ta
        df = prices.copy()
        df.columns = [c.lower() for c in df.columns]
        df.ta.rsi(length=14, append=True)
        df.ta.macd(fast=12, slow=26, signal=9, append=True)
        df.ta.sma(length=20, append=True)
        df.ta.sma(length=50, append=True)
        df.ta.sma(length=200, append=True)
        df.ta.ema(length=20, append=True)
        df.ta.atr(length=14, append=True)
        df.ta.bbands(length=20, std=2, append=True)
        last = df.iloc[-1]
        high52 = float(df["high"].max())
        low52 = float(df["low"].min())
        close = float(last["close"])
        packet["technicals"] = {
            "rsi_14": round2(last.get("RSI_14")),
            "macd": round2(last.get("MACD_12_26_9")),
            "macd_signal": round2(last.get("MACDs_12_26_9")),
            "sma_20": round2(last.get("SMA_20")),
            "sma_50": round2(last.get("SMA_50")),
            "sma_200": round2(last.get("SMA_200")),
            "ema_20": round2(last.get("EMA_20")),
            "atr_14": round2(last.get("ATRr_14")),
            "bb_upper": round2(last.get("BBU_20_2.0")),
            "bb_middle": round2(last.get("BBM_20_2.0")),
            "bb_lower": round2(last.get("BBL_20_2.0")),
            "high_52w": round2(high52),
            "low_52w": round2(low52),
            "pct_from_52w_high": round2((close / high52 - 1) * 100),
            "pct_from_52w_low": round2((close / low52 - 1) * 100),
        }
        packet["technicals"]["note"] = "computed with pandas-ta-classic (maintained fork)"
except Exception as e:
    packet["errors"].append(f"pandas-ta: {type(e).__name__}: {str(e)[:120]}")
    if prices is not None:
        try:
            close = prices["close"]
            packet["technicals"] = {
                "sma_20": round2(close.rolling(20).mean().iloc[-1]),
                "sma_50": round2(close.rolling(50).mean().iloc[-1]),
                "sma_200": round2(close.rolling(200).mean().iloc[-1]),
                "note": "plain pandas fallback",
            }
        except Exception as e2:
            packet["errors"].append(f"plain-pandas fallback: {type(e2).__name__}")

# ---------- 3. Cross-check yfinance vs SEC filings ----------
# Uses the SEC XBRL "company facts" data (the same filings edgartools reads).
def sec_facts():
    from edgar import Company
    cik = int(Company(TICKER).cik)
    email = os.environ.get("SEC_IDENTITY_EMAIL", "user@example.com")
    import requests
    r = requests.get(
        f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json",
        headers={"User-Agent": f"qanicuq {email}"},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()["facts"]

def use_newer_cover(feed_date, cov, cov_date):
    """True when the newest filing's cover-page count is a real number dated after SEC's feed count (DLR Nov 29 2026)."""
    return bool(cov) and cov > 0 and bool(cov_date) and (feed_date is None or str(cov_date) > str(feed_date))

def cover_shares(accn):
    """Cover-page shares outstanding (all share classes) and its date, read from the filing's own XBRL file. SEC's
    company-facts feed leaves out per-class cover counts, so for two-class companies (SPCX, Nike) the packet fell back
    to the quarter's average share count, which put SPCX's market cap 8.9% low (Nov 7 2026)."""
    import requests
    from edgar import Company
    cik = int(Company(TICKER).cik)
    h = {"User-Agent": f"qanicuq {os.environ.get('SEC_IDENTITY_EMAIL', 'user@example.com')}"}
    base = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn.replace('-', '')}"
    r = requests.get(f"{base}/index.json", headers=h, timeout=30)
    r.raise_for_status()
    inst = next(i["name"] for i in r.json()["directory"]["item"] if i["name"].endswith("_htm.xml"))
    r = requests.get(f"{base}/{inst}", headers=h, timeout=60)
    r.raise_for_status()
    return cover_shares_from_xml(r.content)

def cover_shares_from_xml(xml_bytes):
    import xml.etree.ElementTree as ET
    X = "{http://www.xbrl.org/2003/instance}"
    root = ET.fromstring(xml_bytes)
    ctx = {c.get("id"): c for c in root.iter(X + "context")}
    facts = [(e.get("contextRef"), float(e.text)) for e in root
             if e.tag.endswith("}EntityCommonStockSharesOutstanding") and (e.text or "").strip()]
    if not facts:
        return None, None
    date = lambda cid: ctx[cid].find(f"{X}period/{X}instant").text
    newest = max(date(c) for c, _ in facts)
    vals = {c: v for c, v in facts if date(c) == newest}  # one per context: a fact repeated in the filing counts once
    total = [v for c, v in vals.items() if ctx[c].find(f"{X}entity/{X}segment") is None]  # a figure for all classes
    return (total[0] if total else sum(vals.values())), newest

NEWEST_REPORT = None  # the newest 10-Q or 10-K: {"form", "accn", "end"}, from the same submissions call

def foreign_annual_form():
    """'20-F' or '40-F' when the company files as a foreign private issuer (no 10-Q figures), else None."""
    global NEWEST_REPORT
    from edgar import Company
    import requests
    cik = int(Company(TICKER).cik)
    email = os.environ.get("SEC_IDENTITY_EMAIL", "user@example.com")
    r = requests.get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", headers={"User-Agent": f"qanicuq {email}"}, timeout=30)
    r.raise_for_status()
    sub = r.json()
    # SEC industry code: the engine scores manufacturers (2000-3999) with Altman Z, everyone else with Z″
    sic = str(sub.get("sic") or "").strip()
    packet["sic"] = int(sic) if sic.isdigit() else None
    packet["sic_description"] = sub.get("sicDescription") or None
    rec = sub.get("filings", {}).get("recent", {})
    forms = rec.get("form", [])
    NEWEST_REPORT = next(({"form": f, "accn": a, "end": d} for f, a, d in
                          zip(forms, rec.get("accessionNumber", []), rec.get("reportDate", [])) if f in ("10-Q", "10-K") and d), None)
    annual = next((f for f in forms if f in ("10-K", "20-F", "40-F")), None)
    return annual if annual in ("20-F", "40-F") else None

FOREIGN_FORM = None
try:
    FOREIGN_FORM = foreign_annual_form()
except Exception as e:
    packet["errors"].append(f"sec submissions: {type(e).__name__}: {str(e)[:120]}")
if FOREIGN_FORM:
    packet["foreign_filer"] = FOREIGN_FORM
    packet["fundamentals"]["note"] = f"latest available via edgartools from the {FOREIGN_FORM}; may be in the company's own currency, not USD"
    packet["notes"].append(f"Foreign company: files a {FOREIGN_FORM} each year and 6-K reports in between, with no quarterly SEC figures, so only market cap and the annual report's figures can be checked (no P/E or 12-month revenue check).")

def days(e):
    return (pd.Timestamp(e["end"]) - pd.Timestamp(e["start"])).days

def fresh_start_cutoff(by_period, quarters):
    """A company that came out of bankruptcy restarts its books ("fresh-start"): its 10-K then splits the fiscal year
    into the old company's months and the new company's months, so there is no 12-month figure to work out the last
    quarter from. WOLF (emerged Sep 29 2025): fiscal 2026 10-K has Jun 30-Sep 29 2025 (old) and Sep 30 2025-Jun 28 2026
    (new, 9 months, revenue $468.3M), so Q4 = $468.3M - $168.5M - $150.2M = $149.6M.
    Returns (new company's start, period end, period total, [keys of its quarters]) for the newest 10-K period of
    170-349 days whose quarters run back-to-back from its start and leave exactly one quarter (80-100 days) open at
    its end, else None. Quarters ending before that start are the old company's and must not be mixed in."""
    best = None
    for (start, end), e in by_period.items():
        if not str(e.get("form", "")).startswith("10-K") or not 170 <= days(e) <= 349:
            continue
        if any(qe == end for (_, qe) in quarters):
            continue
        inside = sorted(k for k in quarters if k[0] >= start and k[1] < end)
        if not inside or abs((pd.Timestamp(inside[0][0]) - pd.Timestamp(start)).days) > 7:
            continue
        if any(abs((pd.Timestamp(b[0]) - pd.Timestamp(a[1])).days - 1) > 7 for a, b in zip(inside, inside[1:])):
            continue
        if not 80 <= (pd.Timestamp(end) - pd.Timestamp(inside[-1][1])).days <= 100:
            continue
        if best is None or end > best[1]:
            best = (start, end, e["val"], inside)
    return best

def last_4_quarters(entries, dated=False):
    """Return the 4 most recent quarterly values, deriving Q4 = annual - Q1 - Q2 - Q3.
    dated=True: [(quarter end, value)], oldest first."""
    by_period = {}
    for e in entries:
        if "start" not in e:
            continue
        key = (e["start"], e["end"])
        if key not in by_period or e["filed"] > by_period[key]["filed"]:
            by_period[key] = e
    quarters = {k: v["val"] for k, v in by_period.items() if 80 <= days(v) <= 100}
    for (start, end), e in by_period.items():
        if 350 <= days(e) <= 380:
            inside = [v for (qs, qe), v in quarters.items() if qs >= start and qe < end]
            if len(inside) == 3 and not any(qe == end for (_, qe) in quarters):
                quarters[(end, end)] = e["val"] - sum(inside)
    cutoff = fresh_start_cutoff(by_period, quarters)
    if cutoff:
        start, end, val, inside_keys = cutoff
        quarters = {k: v for k, v in quarters.items() if k[1] >= start}  # the old company's quarters drop out
        quarters[(end, end)] = val - sum(quarters[k] for k in inside_keys)
    ordered = sorted(quarters.items(), key=lambda kv: kv[0][1])[-4:]
    if len(ordered) < 4:
        return None
    span = (pd.Timestamp(ordered[-1][0][1]) - pd.Timestamp(ordered[0][0][1])).days
    if span > 300:  # gap in the quarters, don't trust the sum
        return None
    return [(k[1], v) for k, v in ordered] if dated else [v for _, v in ordered]

def split_in_eps(entries):
    """True if a recent EPS period was filed twice with values 1.5x or more apart: a stock split, so the last 4
    quarters mix old- and new-share-count figures. MNST's 2-for-1 split (Aug 2026): Q3 2025 EPS filed as 0.53, then
    0.27, and the summed quarters gave a P/E of 20.8 against the real 41.3."""
    newest = max((e["end"] for e in entries if "start" in e), default=None)
    if newest is None:
        return False
    vals = {}
    for e in entries:
        if "start" in e and (pd.Timestamp(newest) - pd.Timestamp(e["end"])).days <= 456:
            vals.setdefault((e["start"], e["end"]), []).append(e["val"])
    for v in vals.values():
        lo, hi = min(map(abs, v)), max(map(abs, v))
        if lo > 0 and hi / lo >= 1.5 and hi - lo >= 0.05:
            return True
    return False

def filing_durations(accn, tags):
    """{tag: {(start, end): value}} for whole-company figures covering a period, read from a filing's own XBRL file."""
    import requests
    import xml.etree.ElementTree as ET
    from edgar import Company
    X = "{http://www.xbrl.org/2003/instance}"
    cik = int(Company(TICKER).cik)
    h = {"User-Agent": f"qanicuq {os.environ.get('SEC_IDENTITY_EMAIL', 'user@example.com')}"}
    base = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn.replace('-', '')}"
    r = requests.get(f"{base}/index.json", headers=h, timeout=30)
    r.raise_for_status()
    inst = next(i["name"] for i in r.json()["directory"]["item"] if i["name"].endswith("_htm.xml"))
    r = requests.get(f"{base}/{inst}", headers=h, timeout=60)
    r.raise_for_status()
    root = ET.fromstring(r.content)
    span = {}
    for c in root.iter(X + "context"):
        s, e = c.find(f"{X}period/{X}startDate"), c.find(f"{X}period/{X}endDate")
        if s is not None and e is not None and c.find(f"{X}entity/{X}segment") is None:
            span[c.get("id")] = (s.text.strip(), e.text.strip())
    out = {t: {} for t in tags}
    for el in root:
        t = el.tag.split("}")[-1]
        if t in out and el.get("contextRef") in span and (el.text or "").strip():
            out[t].setdefault(span[el.get("contextRef")], float(el.text))
    return out

def ttm_from_filing(figs, form, end, annual_rows):
    """12-month figure ending `end`: a 10-K's full year, or a 10-Q's last full year + this year to date - last year
    to date. SEC's company-facts feed can lag the filings: for OGE (Nov 2026) it stopped at the Q1 10-Q while the
    Q3 10-Q was filed, so the P/E and revenue checks compared yfinance's latest 12 months with an older 12 months."""
    d = lambda a, b: (pd.Timestamp(b) - pd.Timestamp(a)).days
    if form == "10-K":
        return next((v for (s, e), v in figs.items() if e == end and 350 <= d(s, e) <= 380), None)
    ytd = max(((s, e) for (s, e) in figs if e == end), key=lambda p: d(*p), default=None)  # longest span to date
    if ytd is None:
        return None
    prior = next((v for (s, e), v in figs.items() if 358 <= d(e, end) <= 372 and abs(d(s, e) - d(*ytd)) <= 7), None)
    fy_end = str((pd.Timestamp(ytd[0]) - pd.Timedelta(days=1)).date())
    fy = next((e["val"] for e in annual_rows if e.get("end") == fy_end and "start" in e and 350 <= days(e) <= 380), None)
    fy = fy if fy is not None else next((v for (s, e), v in figs.items() if e == fy_end and 350 <= d(s, e) <= 380), None)
    if prior is None or fy is None:
        return None
    return fy + figs[ytd] - prior

def eps_ttm_from_totals(rows):
    """12-month EPS from the company's own filed totals in SEC's feed: a 10-K's full year, or the last full year + this
    year to date - last year to date. Per-share quarters don't add up when the share count moves during the year:
    LEU Nov 29 2026, 2025 quarters 1.60 + 1.59 + 0.19 = 3.38 vs the filed 9 months 3.16, so Q4 2025 came out 0.52
    instead of 0.74 and the 4-quarter sum gave $3.15 (P/E 27.12) vs the filed totals' $3.37 = 3.90 + 2.63 - 3.16
    (Yahoo P/E 25.35, a false 6.53% gap). None if the totals aren't there (then the 4-quarter sum is used)."""
    feed_end = max((e["end"] for e in rows if "start" in e), default="")
    figs = {}
    for e in sorted((e for e in rows if "start" in e), key=lambda e: e["filed"]):
        figs[(e["start"], e["end"])] = e["val"]  # newest filing wins
    full_year = any(e == feed_end and 350 <= (pd.Timestamp(e) - pd.Timestamp(s)).days <= 380 for s, e in figs)
    return ttm_from_filing(figs, "10-K" if full_year else "10-Q", feed_end, rows)

def basic_eps_ttm(rows, nr, read_filing):
    """SEC's 12-month BASIC EPS. Yahoo's trailingEps can be basic, which sits well above diluted when convertible
    notes add shares: VECO Nov 28 2026, Yahoo $0.43 = SEC basic (0.60 + 0.41 - 0.58) vs SEC diluted $0.40 (P/E 88.84
    vs 95.5, a false 6.97% gap). Same source rule as diluted: SEC's feed, or the newest filing's own XBRL file when
    the feed stops before it (VECO's basic feed stopped at Jun 30 2026). read_filing(accn) -> {(start, end): value}.
    None if it can't be worked out."""
    feed_end = max((e["end"] for e in rows if "start" in e), default="")
    if nr and feed_end < nr["end"]:
        return ttm_from_filing(read_filing(nr["accn"]), nr["form"], nr["end"], rows)
    # Feed is current: use the same year + year-to-date - last year-to-date rule on the feed's own figures. Adding
    # 4 rounded quarters drifts: VECO's quarters give 0.01 - 0.01 + 0.19 + 0.22 = $0.41, the filed totals give $0.43.
    v = eps_ttm_from_totals(rows)
    if v is not None:
        return v
    q = last_4_quarters(rows)
    return sum(q) if q else None

def pe_basic_match(cc, sec_pe_basic, limit=5):
    """Move a P/E mismatch to matches when Yahoo's P/E is within `limit`% of SEC's basic-EPS P/E (VECO Nov 28 2026).
    The diluted figure stays in "sec"; the basic one is added so the gap stays visible."""
    if not isinstance(sec_pe_basic, (int, float)):
        return
    for e in [e for e in cc["mismatches"] if e.get("field") == "pe"]:
        d = pct_diff(e[FEED], sec_pe_basic)
        if d is not None and d <= limit:
            cc["mismatches"].remove(e)
            cc["matches"].append({**e, "sec_basic": sec_pe_basic, "pct_diff_basic": round2(d),
                                  "basis": "Yahoo's 12-month EPS matches SEC's basic EPS; the diluted P/E is higher "
                                           "because diluted EPS counts extra shares (convertible notes, options)"})

def revenues_is_side_line(gaap):
    """True when "Revenues" holds a small side figure in some filings, not total sales (VTSI Dec 30 2026: fiscal 2025
    "Revenues" $185,971 vs contract revenue $22,402,188). Total sales can't be far below contract sales, so it counts
    when "Revenues" is under half the contract line for any same period in the last ~2 years. Only if the contract
    line is as up to date as "Revenues", so an out-of-date line is never picked."""
    def newest_filed(tag):
        out = {}
        for e in gaap.get(tag, {}).get("units", {}).get("USD", []):
            k = (e.get("start"), e["end"])
            if k[0] and (k not in out or e["filed"] > out[k]["filed"]):
                out[k] = e
        return {k: e["val"] for k, e in out.items()}
    total = newest_filed("Revenues")
    if not total:
        return False
    newest = max(end for _, end in total)
    for tag in ("RevenueFromContractWithCustomerExcludingAssessedTax", "RevenueFromContractWithCustomerIncludingAssessedTax"):
        contract = newest_filed(tag)
        if not contract or max(end for _, end in contract) < newest:
            continue
        if any(contract[k] > 0 and v < 0.5 * contract[k] for k, v in total.items()
               if k in contract and (pd.Timestamp(newest) - pd.Timestamp(k[1])).days <= 730):
            return True
    return False

def pick_revenue_tag(gaap):
    tags = [  # "Revenues" (the income statement's total) wins a tie: the contract-revenue tag can leave out
        "Revenues",  # regulated, lease or hedging revenue (e.g. OGE, NFG), which made revenue look 6-29% off
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "RevenueFromContractWithCustomerIncludingAssessedTax",
        "SalesRevenueNet",
    ]
    if revenues_is_side_line(gaap):
        tags.remove("Revenues")
    present = [t for t in tags if t in gaap and "USD" in gaap[t]["units"]]
    if not present:
        return None
    return max(present, key=lambda t: max(e["end"] for e in gaap[t]["units"]["USD"]))

sec_market_cap = sec_pe = sec_rev_sum = sec_shares_date = sec_pe_basic = None
sec_q = {}  # SEC's last 4 quarters with their end dates, to roll forward with a newer earnings release
facts = None
try:
    facts = sec_facts()
    gaap = facts.get("us-gaap", {})
    # share count: the cover-page figure, else the balance-sheet one; either is used only if it is under ~13 months
    # old (some filers stopped filing it in this form, e.g. Nike's last one is from 2015, which made market cap 74% off)
    total_shares, stale_end, shares_accn = None, None, None
    for src in (facts.get("dei", {}).get("EntityCommonStockSharesOutstanding", {}),
                gaap.get("CommonStockSharesOutstanding", {})):
        shares = src.get("units", {}).get("shares", [])
        if not shares:
            continue
        latest_accn = max(shares, key=lambda e: (e["filed"], e["end"]))["accn"]
        latest = [e for e in shares if e["accn"] == latest_accn]
        latest_end = max(e["end"] for e in latest)
        if (datetime.utcnow() - datetime.fromisoformat(latest_end)).days > 400:
            stale_end = stale_end or latest_end
            continue
        total_shares = sum(e["val"] for e in latest if e["end"] == latest_end)  # sums share classes
        sec_shares_date = latest_end
        shares_accn = latest_accn
        break
    # SEC's feed can skip the newest 10-Qs: DLR Nov 29 2026, feed's newest count 351,406,070 (Apr 29 2026, Q1 10-Q) vs
    # the Q3 10-Q cover's 378,325,814 (Oct 27 2026), a false 9.56% market-cap gap. Read the newest filing's cover then.
    if total_shares is not None and NEWEST_REPORT and NEWEST_REPORT["accn"] != shares_accn:
        try:
            cov, cov_date = cover_shares(NEWEST_REPORT["accn"])
            if use_newer_cover(sec_shares_date, cov, cov_date):
                packet["sec_shares_basis"] = (f"cover-page shares outstanding on {cov_date}, from the {NEWEST_REPORT['form']} "
                                              f"for the period ending {NEWEST_REPORT['end']} (SEC's data feed's newest "
                                              f"count is from {sec_shares_date})")
                total_shares, sec_shares_date = cov, cov_date
        except Exception as e:
            packet["notes"].append(f"newest filing's cover-page share count unreadable ({type(e).__name__}); "
                                   f"used SEC's data feed count from {sec_shares_date}")
    if total_shares is None:
        # companies with two share classes (e.g. Nike) now file the cover-page count per class, which SEC's
        # company-facts feed leaves out; the diluted weighted-average count from the newest 10-Q/10-K covers all classes
        wavg = [e for e in (gaap.get("WeightedAverageNumberOfDilutedSharesOutstanding")
                            or facts.get("ifrs-full", {}).get("AdjustedWeightedAverageShares") or {}).get("units", {}).get("shares", [])
                if "start" in e and str(e.get("form", "")).startswith(("10-Q", "10-K", "20-F", "40-F"))]
        if wavg:
            newest = max(wavg, key=lambda e: (e["end"], -days(e), e["filed"]))  # newest period, shortest span
            if (datetime.utcnow() - datetime.fromisoformat(newest["end"])).days <= 400:
                total_shares = newest["val"]
                packet["sec_shares_basis"] = (f"diluted weighted-average shares for the period ending {newest['end']} "
                                              + (f"(no undivided shares-outstanding figure filed since {stale_end})" if stale_end
                                                 else "(no undivided shares-outstanding figure filed)"))
                try:  # better: the same filing's cover page, summed over share classes
                    cov, cov_date = cover_shares(newest["accn"])
                    if cov:
                        total_shares, sec_shares_date = cov, cov_date
                        packet["sec_shares_basis"] = (f"cover-page shares outstanding on {cov_date}, all share classes, "
                                                      f"from the {newest.get('form')} filed {newest.get('filed')}")
                except Exception as e:
                    packet["notes"].append(f"cover-page share count unreadable ({type(e).__name__}); used the average share count")
    if total_shares is None:
        packet["errors"].append(f"sec facts: newest SEC share count is from {stale_end}, too old to check market cap"
                                if stale_end else "sec facts: no shares-outstanding figure filed")
    elif quote_price or last_close:
        sec_market_cap = round2(total_shares * (quote_price or last_close))
    if FOREIGN_FORM:  # no 10-Q figures: the quarterly P/E and 12-month revenue checks don't apply
        raise StopIteration
    # some companies switch EPS tags between filings (BB's fiscal-2027 10-Qs use the continuing-operations tag only):
    # read whichever tag has the newest period, preferring EarningsPerShareDiluted on a tie
    eps_rows = lambda t: gaap.get(t, {}).get("units", {}).get("USD/shares", [])
    eps_tag = max(("EarningsPerShareDiluted", "IncomeLossFromContinuingOperationsPerDilutedShare"),
                  key=lambda t: max((e["end"] for e in eps_rows(t)), default=""))
    eps = last_4_quarters(eps_rows(eps_tag))
    eps_sum = sum(eps) if eps else None
    if eps:  # same 12 months, from the filed totals rather than adding per-share quarters (LEU Nov 29 2026)
        eps_total = eps_ttm_from_totals(eps_rows(eps_tag))
        if eps_total is not None:
            eps_sum = eps_total
    rev_tag = pick_revenue_tag(gaap)
    rev_rows = gaap[rev_tag]["units"]["USD"] if rev_tag else []
    rev = last_4_quarters(rev_rows) if rev_tag else None
    rev_sum = sum(rev) if rev else None
    sec_q = {"eps": last_4_quarters(eps_rows(eps_tag), dated=True), "rev": last_4_quarters(rev_rows, dated=True) if rev_tag else None}
    # SEC's company-facts feed can stop before the newest 10-Q/10-K: then read that filing's own figures
    feed_end = lambda rows: max((e["end"] for e in rows if "start" in e), default="")
    nr = NEWEST_REPORT
    behind = [(t, rows) for t, rows in ((eps_tag, eps_rows(eps_tag)), (rev_tag, rev_rows))
              if t and nr and feed_end(rows) < nr["end"]]
    if behind:
        try:
            figs = filing_durations(nr["accn"], [t for t, _ in behind])
            for t, rows in behind:
                sec_q["eps" if t == eps_tag else "rev"] = None  # the sum came from the filing, not 4 dated quarters
                v = ttm_from_filing(figs[t], nr["form"], nr["end"], rows)
                if t == eps_tag:
                    eps_sum = v
                else:
                    rev_sum = v
                packet["notes"].append(
                    f"SEC's data feed for {t} ends {feed_end(rows) or 'nowhere'}, before the newest {nr['form']} (period ending "
                    f"{nr['end']}); the 12 months ending {nr['end']} were read from that filing's own XBRL file"
                    + ("." if v is not None else ", but could not be worked out, so this check was skipped."))
        except Exception as e:
            packet["errors"].append(f"sec filing figures: {type(e).__name__}: {str(e)[:120]}")
            for t, _ in behind:
                if t == eps_tag:
                    eps_sum = None
                else:
                    rev_sum = None
    basic_rows = eps_rows("EarningsPerShareBasic")
    if (quote_price or last_close) and basic_rows and not split_in_eps(basic_rows):
        try:
            b = basic_eps_ttm(basic_rows, nr, lambda accn: filing_durations(accn, ["EarningsPerShareBasic"])["EarningsPerShareBasic"])
            if b is not None and b > 0:
                sec_pe_basic = round2((quote_price or last_close) / b)
        except Exception as e:
            packet["notes"].append(f"SEC basic EPS not read ({type(e).__name__}); P/E compared with diluted EPS only")
    if eps_sum is not None and split_in_eps(eps_rows(eps_tag)):
        sec_pe = "split"
        sec_q["eps"] = None
    elif eps_sum is not None and (quote_price or last_close) and eps_sum > 0:
        sec_pe = round2((quote_price or last_close) / eps_sum)
    elif eps_sum is not None and eps_sum <= 0:
        sec_pe = "negative"
    elif eps_sum is None and not any(t == eps_tag for t, _ in behind):
        packet["errors"].append("sec facts: fewer than 4 quarters of diluted EPS")
    if rev_sum is not None:
        sec_rev_sum = round2(rev_sum)
except StopIteration:
    pass
except Exception as e:
    packet["errors"].append(f"sec facts: {type(e).__name__}: {str(e)[:120]}")

def release_share_count(text):
    """(shares, ISO date) from a results release's line "the total number of shares issued and outstanding as of
    <date> was <N>", else (None, None). A foreign filer's SEC share count comes only from its yearly 20-F cover, so for
    a company issuing shares (NBIS, Nov 19 2026: 253.0M at Dec 31 2025 vs 292.9M at Sep 30 2026) it goes out of date."""
    m = re.search(r"total\s+number\s+of\s+shares\s+issued\s+and\s+outstanding\s+as\s+of\s+"
                  r"([A-Z][a-z]+\s+\d{1,2},\s*\d{4})\s+was\s+([\d,]+)", text or "")
    if not m:
        return None, None
    try:
        when = datetime.strptime(re.sub(r"\s+", " ", m.group(1)).replace(", ", ","), "%B %d,%Y").date().isoformat()
    except ValueError:
        return None, None
    return int(m.group(2).replace(",", "")), when

def _release_nums(line):
    """Numbers printed on a release line, in order: (1.30) is negative; percentages and parts of words or dates are skipped."""
    out = []
    for m in re.finditer(r"(\()?(\d[\d,]*(?:\.\d+)?)(\))?(%)?", line or ""):
        before = line[m.start() - 1] if m.start() else " "
        after = line[m.end()] if m.end() < len(line) else " "
        if m.group(4) or before.isalpha() or before in "-/." or after in "-/" or after.isalpha():
            continue
        try:
            v = float(m.group(2).replace(",", ""))
        except ValueError:
            continue
        out.append(-v if m.group(1) and m.group(3) else v)
    return out

REV_LABELS = {"revenue", "revenues", "total revenue", "total revenues", "net revenue", "net revenues", "total net revenue",
              "total net revenues", "net sales", "total net sales", "revenue, net", "revenues, net", "sales"}

def roll_ttm(text, quarters, kind):
    """(12-month total, how) for the window that ends one quarter after SEC's last 4 quarters, else (None, None).
    Between a results release and its 10-Q, SEC's 4 quarters stop one quarter short, while Webull or yfinance may already
    count the new quarter (NVDA, Nov 19 2026: SEC $302.97B to Jul 26 vs Webull $361.81B; $302,969M - $57,006M +
    $115,844M = $361,807M). The release line's first two numbers are taken as the new quarter and the same quarter a
    year earlier, and used only if that year-ago number equals SEC's own oldest quarter, the one that drops out.
    quarters: [(end, value)] oldest first; kind: "revenue" or "eps" (diluted)."""
    if not text or not quarters or len(quarters) != 4 or not quarters[0][1]:
        return None, None
    end0, v0 = quarters[0]
    for i, line in enumerate(text.split("\n"), 1):
        label = re.split(r"[\d|$(]", line.lstrip("| "), maxsplit=1)[0].strip().rstrip(":").strip().lower()
        if kind == "revenue":
            if label not in REV_LABELS:
                continue
        elif "diluted" not in label or any(w in label for w in ("share count", "shares", "weighted", "non-gaap", "adjusted")):
            continue
        nums = _release_nums(line)
        if len(nums) < 2:
            continue
        cur, ya = nums[0], nums[1]
        for scale in ((1, 1e3, 1e6) if kind == "revenue" else (1,)):
            # within the release's rounding: half a unit of its scale ($0.5M in a table of millions), half a cent for EPS
            if abs(ya * scale - v0) <= (0.5 * scale if kind == "revenue" else 0.005):
                if kind == "revenue" and cur <= 0:
                    return None, None
                new = cur * scale
                total = sum(v for _, v in quarters) - v0 + new
                f = (lambda x: f"${x:,.0f}") if kind == "revenue" else (lambda x: f"${x:.2f}")
                return total, (f"SEC's 4 quarters to {quarters[-1][0]} ({f(sum(v for _, v in quarters))}) minus the quarter "
                               f"ending {end0} ({f(v0)}) plus the new quarter ({f(new)}) = {f(total)}, from the earnings "
                               f"release, line {i}: \"{line[:120]}\"; the release's year-ago figure matches SEC's {end0} quarter")
    return None, None

def compare_field(field, yf_val, sec_val, threshold):
    if yf_val is None or sec_val is None:
        packet["errors"].append(f"cross_check missing {field}: {FEED}={yf_val}, sec={sec_val}")
        return
    diff = pct_diff(yf_val, sec_val)
    if diff is None:
        packet["errors"].append(f"cross_check cannot compute {field}")
        return
    entry = {"field": field, FEED: yf_val, "sec": sec_val, "pct_diff": round2(diff)}
    if field == "market_cap" and packet.get("sec_shares_basis"):
        entry["basis"] = "SEC share count: " + packet["sec_shares_basis"]
    if diff > threshold:
        packet["cross_check"]["mismatches"].append(entry)
    else:
        packet["cross_check"]["matches"].append(entry)

if FOREIGN_FORM:
    compare_field("market_cap", yf_market_cap, sec_market_cap, 5)
else:
    compare_field("market_cap", yf_market_cap, sec_market_cap, 5)
    if sec_pe == "negative":
        packet["cross_check"]["matches"].append({"field": "pe", "note": "last 4 quarters EPS negative, P/E not meaningful", FEED: yf_pe})
    elif sec_pe == "split":
        packet["cross_check"]["matches"].append({"field": "pe", "note": "stock split inside the last 4 quarters: SEC's EPS figures mix old and new share counts, so the P/E check was skipped", FEED: yf_pe})
    else:
        compare_field("pe", yf_pe, sec_pe, 5)  # Yahoo and SEC EPS come from different sources; up to 5% apart is normal (JBL Nov 28 2026)
        pe_basic_match(packet["cross_check"], sec_pe_basic)  # Yahoo may use basic EPS (VECO Nov 28 2026)
    if yf_revenue_ttm is not None:
        yf_rev_sum = yf_revenue_ttm
    elif yf_revenue_4q is not None and len(yf_revenue_4q) < 4:
        packet["errors"].append(f"yfinance returned only {len(yf_revenue_4q)} quarters of revenue")
        yf_rev_sum = None
    else:
        yf_rev_sum = round2(sum(yf_revenue_4q)) if yf_revenue_4q else None
    compare_field("revenue_4q_sum", yf_rev_sum, sec_rev_sum, 2)

# ---------- 3b. Governance, special situations and annual SEC figures ----------
# Walk-away signals from Financial Shenanigans §4.1 and special situations from Greenblatt §4.
WALK_AWAY_ITEMS = {"4.01": "Auditor changed (8-K item 4.01)", "4.02": "Prior financial statements can't be relied on (8-K item 4.02, restatement)"}
WATCH_ITEMS = {"5.02": "Director or officer departure/appointment (8-K item 5.02)", "1.03": "Bankruptcy or receivership (8-K item 1.03)", "2.01": "Acquisition or sale of assets completed (8-K item 2.01)", "2.06": "Material impairment (8-K item 2.06)", "3.01": "Delisting notice or listing-rule failure (8-K item 3.01)"}
SPECIAL_FORMS = {"10-12B": "Spinoff registration (Form 10)", "10-12G": "Spinoff/registration (Form 10)", "SC 13D": "Activist or 5%+ holder with intent (13D)", "SC 13D/A": "13D amendment", "SC TO-T": "Tender offer by a third party", "SC TO-I": "Issuer tender offer (buyback)", "SC 14D9": "Response to a tender offer", "DEFM14A": "Merger proxy", "S-4": "Merger/exchange registration", "PREM14A": "Preliminary merger proxy"}
DILUTION_FORMS = {"S-1", "S-3", "S-3ASR", "424B5", "424B4", "424B3", "F-3"}

def sec_get(url):
    import requests
    email = os.environ.get("SEC_IDENTITY_EMAIL", "user@example.com")
    r = requests.get(url, headers={"User-Agent": f"qanicuq {email}"}, timeout=30)
    r.raise_for_status()
    return r.json()

FINANCE_ROLES = ("chief financial officer", "chief accounting officer", "principal accounting officer",
                 "principal financial officer", "controller")
LEAVING = ("resign", "retire", "depart", "step down", "stepping down", "will leave", "leaving", "terminat", "separat",
           "transition", "step away", "stepping away", "succeed", "successor", "replace", "cease")
CHANGE = LEAVING + ("appoint", "elect", "named", "promot", "successor")
INTERNAL_MOVE = ("accepted a new position", "accepted a new role", "new position within", "new role within",
                 "will transition into", "non-executive officer position")

def classify_502(html_text):
    """Item 5.02 covers officer/director changes AND pay plans. Read the item's own text (not its standard heading,
    which always says "departure ... appointment ... compensatory") and return (kind, first telling sentence)."""
    import re, html as _h
    t = re.sub(r"\s+", " ", _h.unescape(re.sub(r"<[^>]+>", " ", html_text)))
    low = t.lower()
    starts = [m.end() for m in re.finditer(r"item\s*5\.02", low)]
    if not starts:
        return "unclear", ""
    # the item's own heading ("Item 5.02 Departure of Directors ...") marks where its text starts; later mentions are
    # cross-references such as "described in Item 5.02 above"
    heads = [i for i in starts if "departure" in low[i:i + 40]]
    body = low[(heads or starts)[0]:]
    nxt = re.search(r"item\s*\d\.\d\d|signature", body)  # the item ends at the next item or the signatures
    if nxt:
        body = body[:nxt.start()]
    body = re.sub(r"^[^a-z]*departure of directors.*?compensatory arrangements of certain officers\.?", "", body).strip()
    # a finance role within ~300 characters before (or 100 after) a leaving word; not sentence splits, which
    # break on "Inc." and similar
    appointed = re.search(r"\b(?:appoint|named)", body)
    # a new officer's biography ("Mr. McKenzie, 55, retired from the company in July 2026 ...") is career history,
    # not someone leaving: skip leaving words within 400 characters after a "name, age," biography opening
    bios = [b.end() for b in re.finditer(r"\b(?:mr|ms|mrs|dr)\.\s+[a-z'’-]+,\s+(?:age\s+)?\d{2},", body)]
    for m in re.finditer(r"\b(?:" + "|".join(re.escape(w) for w in LEAVING) + ")", body):
        # an interim holder stepping aside because someone was appointed is a handover, not a departure (NKE 8-K
        # Nov 9 2026: the CFO "will cease serving as interim corporate controller" as a new chief accounting officer starts)
        if appointed and "interim" in body[m.end():m.end() + 60]:
            continue
        if any(0 <= m.start() - b <= 400 for b in bios):
            continue
        # a finance officer moving to another job inside the company is a handover, not a departure (ETN 8-K
        # Oct 5 2026: the controller "accepted a new position" and moved to a finance job in the Electrical business)
        after = body[m.start():m.end() + 400]
        if any(p in after for p in INTERNAL_MOVE) and "retire" not in after:
            continue
        # a finance officer who hands over one title but keeps their job is not leaving (ELF 8-K Nov 16 2026: the CAO
        # became principal accounting officer, "succeeding" the CFO in that role; "Ms. Fields will continue to serve as
        # Senior Vice President, Chief Financial Officer"); only the word "succeed" is skipped, and only when the stay
        # sentence names a finance role and has no end date, so a real exit worded "step down", "depart" etc. still counts
        stays = re.search(r"([a-z'’-]+) will continue to serve as ([^.]{0,120})", body)
        if (body.startswith("succeed", m.start()) and stays and stays.group(1) in (re.match(r"succeed\w*\s+([^,.;]{1,60})", body[m.start():]) or [""] * 2)[1]
                and re.search(r"chief financial officer|chief accounting officer|\bcfo\b", stays.group(2))
                and not re.search(r"\b(?:until|through)\b|subsidiar|division|segment|business unit", stays.group(2)) and not re.search(r"\b(?:resign|retire)", body)):
            continue
        win = body[max(0, m.start() - 300):m.end() + 100]
        if any(r in win for r in FINANCE_ROLES) or re.search(r"\b(?:cfo|cao)\b", win):
            return "finance officer departure", body[max(0, m.start() - 200):m.end() + 80].strip()
    m = re.search(r"\b(?:" + "|".join(re.escape(w) for w in CHANGE) + ")", body)
    if m:
        return "officer or director change", body[max(0, m.start() - 150):m.end() + 80].strip()
    return "pay plan only", body[:220]

def classify_recent_502(gov, today=None):
    """Read each item-5.02 8-K from the last 183 days (at most 8) and label what it is."""
    import requests
    email = os.environ.get("SEC_IDENTITY_EMAIL", "user@example.com")
    cutoff = str((today or datetime.utcnow().date()) - timedelta(days=183))
    n = 0
    for w in gov.get("watch") or []:
        if "item 5.02" not in w.get("issue", "") or w.get("date", "") < cutoff or n >= 8:
            continue
        n += 1
        try:
            r = requests.get(w["url"], headers={"User-Agent": f"qanicuq {email}"}, timeout=30)
            r.raise_for_status()
            w["kind"], w["sentence"] = classify_502(r.text)
        except Exception as e:
            w["kind"], w["sentence"] = "unread", f"could not read the filing ({type(e).__name__})"

def governance_from_submissions(sub, today=None):
    """Return (governance dict, display filings list) from a data.sec.gov submissions JSON."""
    rec = sub.get("filings", {}).get("recent", {})
    forms, dates, items, accns, docs = (rec.get(k, []) for k in ("form", "filingDate", "items", "accessionNumber", "primaryDocument"))
    cik = int(sub.get("cik", 0) or 0)
    today = today or datetime.utcnow().date()
    cutoff = str(today - timedelta(days=730))
    gov = {"window": "last 24 months", "walk_away": [], "watch": [], "special_situations": [], "dilution_filings": [], "amendments": []}
    shown = []
    for i, form in enumerate(forms):
        date = dates[i] if i < len(dates) else ""
        accn = accns[i] if i < len(accns) else ""
        doc = docs[i] if i < len(docs) else ""
        url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn.replace('-', '')}/{doc}" if accn and doc else ""
        if form in ("10-K", "10-Q", "8-K", "20-F", "40-F", "6-K", "10-K/A", "10-Q/A", "DEF 14A") and len(shown) < 5:
            shown.append({"form": form, "date": date, "url": url})
        if date < cutoff:
            continue
        entry = {"form": form, "date": date, "url": url}
        if form.startswith("NT 10-K") or form.startswith("NT 10-Q") or form.startswith("NT 20-F"):
            gov["walk_away"].append({**entry, "issue": f"Late filing notice ({form})"})
        if form in ("10-K/A", "10-Q/A"):
            gov["amendments"].append({**entry, "issue": f"Amended report ({form}); check whether it restates numbers or only adds Part III"})
        if form.startswith("8-K"):
            its = [x.strip() for x in str(items[i] if i < len(items) else "").split(",") if x.strip()]
            for it in its:
                if it in WALK_AWAY_ITEMS:
                    gov["walk_away"].append({**entry, "issue": WALK_AWAY_ITEMS[it]})
                elif it in WATCH_ITEMS:
                    gov["watch"].append({**entry, "issue": WATCH_ITEMS[it]})
        if form in SPECIAL_FORMS:
            gov["special_situations"].append({**entry, "issue": SPECIAL_FORMS[form]})
        if form in DILUTION_FORMS:
            gov["dilution_filings"].append(entry)
    for k in ("watch", "special_situations", "dilution_filings", "amendments"):
        gov[k] = gov[k][:12]
    return gov, shown

ANNUAL_TAGS = {
    "revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet"],
    "operating_income": ["OperatingIncomeLoss"],
    "net_income": ["NetIncomeLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"],  # 2nd: e.g. IRM (NetIncomeLoss ends 2010)
    "cfo": ["NetCashProvidedByUsedInOperatingActivities"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireOtherPropertyPlantAndEquipment"],  # 2nd: e.g. Lilly
    "acquisitions": ["PaymentsToAcquireBusinessesNetOfCashAcquired"],
    # extra lines for settling a Webull-vs-SEC mismatch (the cloud helper can't reach the SEC, so they travel here)
    "revenue_total": ["Revenues"],
    "revenue_contract": ["RevenueFromContractWithCustomerExcludingAssessedTax", "RevenueFromContractWithCustomerIncludingAssessedTax"],
    "gross_profit": ["GrossProfit"],
    "cost_of_revenue": ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"],
    "operating_expenses": ["OperatingExpenses", "CostsAndExpenses"],
    "sga": ["SellingGeneralAndAdministrativeExpense"],
    "research_development": ["ResearchAndDevelopmentExpense", "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost"],
    "restructuring": ["RestructuringCharges"],
    "impairment": ["GoodwillImpairmentLoss", "AssetImpairmentCharges"],
    "interest_expense": ["InterestExpense", "InterestExpenseNonoperating"],
    "pretax_income": ["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
                      "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"],
    "nonoperating": ["NonoperatingIncomeExpense"],
}

# foreign filers using international accounting rules (IFRS) tag their 20-F/40-F figures with these names instead
IFRS_TAGS = {
    "revenue": ["Revenue", "RevenueFromContractsWithCustomers"],
    "operating_income": ["ProfitLossFromOperatingActivities"],
    "net_income": ["ProfitLossAttributableToOwnersOfParent", "ProfitLoss"],
    "cfo": ["CashFlowsFromUsedInOperatingActivities"],
    "capex": ["PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities", "PurchaseOfPropertyPlantAndEquipment"],
    "acquisitions": ["CashFlowsUsedInObtainingControlOfSubsidiariesOrOtherBusinessesClassifiedAsInvestingActivities"],
    "revenue_total": ["Revenue"],
    "revenue_contract": ["RevenueFromContractsWithCustomers"],
    "gross_profit": ["GrossProfit"],
    "cost_of_revenue": [],
    "operating_expenses": [],
    "sga": ["SellingGeneralAndAdministrativeExpense"],
    "research_development": ["ResearchAndDevelopmentExpense"],
    "restructuring": [],
    "impairment": ["ImpairmentLossRecognisedInProfitOrLoss"],
    "interest_expense": ["FinanceCosts", "InterestExpense"],
    "pretax_income": ["ProfitLossBeforeTax"],
}
ANNUAL_FORMS = ("10-K", "10-K/A", "20-F", "20-F/A", "40-F", "40-F/A")

def new_listing_from_submissions(sub, today=None):
    """A recent IPO (e.g. SPCX, June 2026) can't have four quarters or an annual report on file with the SEC yet.
    Returns {ipo_prospectus, first_report, quarterly_reports} when the company filed an IPO prospectus (424B4) and its
    first 10-Q/10-K/20-F/40-F is under 15 months old; else None. Skipped when SEC pages the history (older filings
    not in this file), because then the first report can't be seen."""
    if sub.get("filings", {}).get("files"):
        return None
    rec = sub.get("filings", {}).get("recent", {})
    pairs = sorted(zip(rec.get("filingDate", []), rec.get("form", [])))
    reports = [(d, f) for d, f in pairs if f in ("10-Q", "10-K", "20-F", "40-F")]
    today = today or datetime.utcnow().date()
    if not reports or reports[0][0] < str(today - timedelta(days=456)):
        return None
    ipo = [d for d, f in pairs if f == "424B4" and d <= reports[0][0]]
    if not ipo:
        return None
    return {"ipo_prospectus": ipo[-1], "first_report": reports[0][0],
            "quarterly_reports": sum(1 for _, f in reports if f == "10-Q"),
            "annual_reports": sum(1 for _, f in reports if f != "10-Q")}

def report_currency(tax, tags):
    """The currency the company reports its revenue in (USD, EUR, INR, ...): the unit with the newest annual figure."""
    best = None
    for tag in tags:
        for unit, entries in tax.get(tag, {}).get("units", {}).items():
            ends = [e["end"] for e in entries if e.get("form") in ANNUAL_FORMS and "start" in e]
            if ends and (best is None or max(ends) > best[1]):
                best = (unit, max(ends))
    return best[0] if best else None

def annual_series(gaap, tags, years=5, unit="USD", used=None, key=None):
    """Fiscal-year values from 10-K/20-F/40-F filings: {fy_end: value}, newest first, using the tag with the latest data.
    When used is a dict, used[key] is set to that tag's name (so the SEC link points at the line actually compared)."""
    best, best_tag = {}, None
    for tag in tags:
        units = gaap.get(tag, {}).get("units", {}).get(unit, [])
        vals = {}
        for e in units:
            if e.get("form") not in ANNUAL_FORMS or "start" not in e:
                continue
            if not 350 <= days(e) <= 380:
                continue
            if e["end"] not in vals or e["filed"] > vals[e["end"]]["filed"]:
                vals[e["end"]] = e
        if vals and (not best or max(vals) > max(best)):
            best, best_tag = vals, tag
    if used is not None and best_tag:
        used[key] = best_tag
    return {end: round2(best[end]["val"]) for end in sorted(best, reverse=True)[:years]}

try:
    from edgar import Company as _Co
    _cik = int(_Co(TICKER).cik)
    packet["cik"] = _cik  # lets the worker link straight to the SEC figures when sources disagree
    _sub = sec_get(f"https://data.sec.gov/submissions/CIK{_cik:010d}.json")
    gov, shown = governance_from_submissions(_sub)
    packet["new_listing"] = new_listing_from_submissions(_sub)
    classify_recent_502(gov)
    packet["governance"] = gov
    if shown:
        packet["filings"] = shown  # 10-K/10-Q/8-K first, instead of the newest five of any form (often Form 4s)
except Exception as e:
    packet["errors"].append(f"sec submissions: {type(e).__name__}: {str(e)[:120]}")

def fill_newest_annual(facts, sub):
    """SEC's company-facts feed can miss a whole annual report: Wipro's 20-F for the year to March 2026 (filed June 2
    2026) was still absent on Nov 7 2026, so the report held as 'newest 20-F figures over 13 months old'. When the
    filing list shows a newer 10-K/20-F/40-F than the feed's newest full year, read that filing's own XBRL file and add
    its full-year figures to the facts. Returns a note when it added any, else None."""
    import requests
    rec = sub.get("filings", {}).get("recent", {})
    rows = [r for r in zip(rec.get("form", []), rec.get("reportDate", []), rec.get("filingDate", []),
                           rec.get("accessionNumber", [])) if r[0] in ("10-K", "20-F", "40-F") and r[1]]
    if not rows:
        return None
    form, end, filed, accn = max(rows, key=lambda r: r[1])
    have = [e["end"] for tax, tm in (("us-gaap", ANNUAL_TAGS), ("ifrs-full", IFRS_TAGS)) for tag in tm["revenue"]
            for es in facts.get(tax, {}).get(tag, {}).get("units", {}).values() for e in es
            if e.get("form") in ANNUAL_FORMS and "start" in e]
    if have and max(have) >= end:
        return None
    h = {"User-Agent": f"qanicuq {os.environ.get('SEC_IDENTITY_EMAIL', 'user@example.com')}"}
    base = f"https://www.sec.gov/Archives/edgar/data/{int(sub['cik'])}/{accn.replace('-', '')}"
    r = requests.get(f"{base}/index.json", headers=h, timeout=30)
    r.raise_for_status()
    inst = next(i["name"] for i in r.json()["directory"]["item"] if i["name"].endswith("_htm.xml"))
    r = requests.get(f"{base}/{inst}", headers=h, timeout=120)
    r.raise_for_status()
    return fill_from_xml(facts, r.content, form, end, filed, accn)

def fill_from_xml(facts, xml_bytes, form, end, filed, accn):
    import xml.etree.ElementTree as ET
    X = "{http://www.xbrl.org/2003/instance}"
    root = ET.fromstring(xml_bytes)
    starts = {}  # whole-company contexts (no segment) covering a period that ends on the report date
    for c in root.iter(X + "context"):
        s, e = c.find(f"{X}period/{X}startDate"), c.find(f"{X}period/{X}endDate")
        if c.find(f"{X}entity/{X}segment") is None and s is not None and e is not None and e.text.strip() == end:
            starts[c.get("id")] = s.text.strip()
    units = {u.get("id"): u.find(X + "measure").text.split(":")[-1] for u in root.iter(X + "unit") if u.find(X + "measure") is not None}
    wanted = {"us-gaap": {t for ts in ANNUAL_TAGS.values() for t in ts}, "ifrs-full": {t for ts in IFRS_TAGS.values() for t in ts}}
    seen = set()
    for el in root:
        if not el.tag.startswith("{") or not (el.text or "").strip():
            continue
        ns, name = el.tag[1:].split("}", 1)
        tax = "ifrs-full" if ns.endswith("/ifrs-full") else "us-gaap" if "fasb.org/us-gaap" in ns else None
        cid, unit = el.get("contextRef"), units.get(el.get("unitRef"))
        if tax is None or name not in wanted[tax] or cid not in starts or unit is None or (tax, name, unit, starts[cid]) in seen:
            continue
        seen.add((tax, name, unit, starts[cid]))
        facts.setdefault(tax, {}).setdefault(name, {}).setdefault("units", {}).setdefault(unit, []).append(
            {"start": starts[cid], "end": end, "val": float(el.text), "form": form, "filed": filed, "accn": accn})
    if not seen:
        return None
    return f"Fiscal year ending {end} read from the {form} filed {filed} itself (SEC's company-facts feed did not have it yet)."

try:
    _sub_ok = globals().get("_sub")
    if facts and _sub_ok:
        try:
            _filled = fill_newest_annual(facts, _sub_ok)
            if _filled:
                packet["notes"].append(_filled)
        except Exception as e:
            packet["errors"].append(f"newest annual filing: {type(e).__name__}: {str(e)[:120]}")
    tax_name, tags_map = "us-gaap", ANNUAL_TAGS
    # use IFRS when its newest full year is newer than US GAAP's: FRO switched to IFRS from 2022, so its US GAAP
    # figures stop at 2021 and were being compared with Webull's restated 2021 numbers (Nov 14 2026)
    def _newest_rev(tax, tags):
        return max([e["end"] for tag in tags for es in facts.get(tax, {}).get(tag, {}).get("units", {}).values()
                    for e in es if e.get("form") in ANNUAL_FORMS and "start" in e] or [""])
    # net income too, so a foreign bank (no revenue tag) still switches
    if facts and FOREIGN_FORM and (_newest_rev("ifrs-full", IFRS_TAGS["revenue"] + IFRS_TAGS["net_income"])
                                   > _newest_rev("us-gaap", ANNUAL_TAGS["revenue"] + ANNUAL_TAGS["net_income"])):
        tax_name, tags_map = "ifrs-full", IFRS_TAGS
    gaap_all = facts.get(tax_name, {}) if facts else {}
    # banks file no revenue tag (e.g. HOPE): take the currency from net income so the annual section is still built
    cur_unit = (report_currency(gaap_all, tags_map["revenue"]) or report_currency(gaap_all, tags_map["net_income"])) if gaap_all else None
    if gaap_all and cur_unit:
        _used = {}
        if tax_name == "us-gaap" and revenues_is_side_line(gaap_all):
            tags_map = {**tags_map, "revenue": [t for t in tags_map["revenue"] if t != "Revenues"]}
        packet["annual"] = {k: annual_series(gaap_all, tags, unit=cur_unit, used=_used, key=k) for k, tags in tags_map.items()}
        fcf_acq = {}
        for end, cfo in packet["annual"]["cfo"].items():
            capex = packet["annual"]["capex"].get(end) or 0
            acq = packet["annual"]["acquisitions"].get(end) or 0
            if cfo is not None:
                fcf_acq[end] = round2(cfo - capex - acq)
        packet["annual"]["fcf_after_acquisitions"] = fcf_acq
        # some companies file no operating-income line (e.g. Nike); build it from the filed lines so it can still be
        # checked: gross profit minus selling/admin and R&D. A gap the build can't explain goes to the settle step.
        an = packet["annual"]
        oi, rd = an["operating_income"], an.get("research_development") or {}
        # only under US rules: IFRS income statements carry other operating lines this simple build would miss
        built = [y for y, gp in an["gross_profit"].items() if y not in oi and an["sga"].get(y) is not None] if tax_name == "us-gaap" else []
        for y in built:
            oi[y] = round2(an["gross_profit"][y] - an["sga"][y] - (rd.get(y) or 0))
        # no gross-profit line either (e.g. Lilly): profit before tax minus the filed non-operating line
        nonop = an.get("nonoperating") or {}
        built2 = [y for y, pt in an["pretax_income"].items() if y not in oi and nonop.get(y) is not None] if tax_name == "us-gaap" else []
        for y in built2:
            oi[y] = round2(an["pretax_income"][y] - nonop[y])
        # last resort, no gross-profit or non-operating line (e.g. Eaton, whose operating-income tag stops at 2019):
        # revenue minus cost of revenue minus selling/admin and R&D
        cost = an.get("cost_of_revenue") or {}
        built3 = [y for y in an["revenue"] if y not in oi and cost.get(y) is not None and an["sga"].get(y) is not None] if tax_name == "us-gaap" else []
        for y in built3:
            oi[y] = round2(an["revenue"][y] - cost[y] - an["sga"][y] - (rd.get(y) or 0))
        an["operating_income"] = dict(sorted(oi.items(), reverse=True))
        if built:
            an["operating_income_basis"] = ("built from SEC gross profit minus selling and admin" + (" minus R&D" if rd else "")
                                            + " for fiscal years ending " + ", ".join(sorted(built, reverse=True))
                                            + " (no operating-income line filed)")
        if built2:
            an["operating_income_basis"] = ((an["operating_income_basis"] + "; ") if built else "") + (
                "built from SEC profit before tax minus non-operating income for fiscal years ending "
                + ", ".join(sorted(built2, reverse=True)) + " (no operating-income or gross-profit line filed)")
        if built3:
            an["operating_income_basis"] = ((an["operating_income_basis"] + "; ") if (built or built2) else "") + (
                "built from SEC revenue minus cost of revenue minus selling and admin" + (" minus R&D" if rd else "")
                + " for fiscal years ending " + ", ".join(sorted(built3, reverse=True))
                + " (no operating-income, gross-profit or non-operating line filed)")
        packet["annual"]["note"] = (f"Fiscal years from {FOREIGN_FORM or '10-K'} XBRL ({tax_name}), in {cur_unit}, newest first. "
                                    "capex and acquisitions are cash paid (positive).")
        packet["annual"]["currency"] = cur_unit
        packet["annual"]["taxonomy"] = tax_name
        packet["annual"]["tags"] = _used
        packet["annual"]["newest_end"] = max(packet["annual"]["revenue"]) if packet["annual"]["revenue"] else None
except Exception as e:
    packet["errors"].append(f"sec annual: {type(e).__name__}: {str(e)[:120]}")

# ---------- 4. fredapi ----------
try:
    from fredapi import Fred
    key = os.environ.get("FRED_API_KEY")
    if not key:
        raise ValueError("FRED_API_KEY not set")
    fred = Fred(api_key=key)
    series = {
        "DGS3MO": "3m_treasury",
        "DGS10": "10y_treasury",
        "FEDFUNDS": "fed_funds",
        "CPIAUCSL": "cpi_yoy_pct",
        "UNRATE": "unemployment",
    }
    # each rate is fetched on its own, with 2 retries: one failed call (NKE, Nov 19 2026: "ValueError: None" on the
    # 10-year rate) used to stop the loop and drop every rate after it
    for code, name in series.items():
        s = None
        for attempt in range(3):
            try:
                s = fred.get_series(code)
                break
            except Exception as e:
                if attempt == 2:
                    packet["errors"].append(f"fredapi {code}: {type(e).__name__}: {str(e)[:120]}")
                else:
                    time.sleep(3 * (attempt + 1))
        if s is not None and not s.empty:
            s = s.dropna()
            latest = s.iloc[-1]
            if code == "CPIAUCSL":  # index level -> % change vs 12 months earlier
                latest = (s.iloc[-1] / s.iloc[-13] - 1) * 100
            date = s.index[-1].strftime("%Y-%m-%d")
            packet["macro"][name] = {"value": round2(latest), "date": date}
except Exception as e:
    packet["errors"].append(f"fredapi: {type(e).__name__}: {str(e)[:120]}")

# ---------- 4b. the S&P 500's own P/E and P/B (Dreman Rule 21: sell when no longer cheap vs the market) ----------
# Source: Yahoo's holdings table for SPY. Its "Price/Earnings" and "Price/Book" rows are earnings and book YIELDS
# (0.0416 = 4.16%), so the ratios are their inverse; tested 2026-11-06: P/E 24.0, P/B 5.08 vs multpl.com 25.1 and 5.27.
# Yahoo's own SPY "priceToBook" field (1.71) is not the index's P/B and is not used.
try:
    import yfinance as yf
    eh = yf.Ticker("SPY").funds_data.equity_holdings
    col = "SPY" if "SPY" in eh.columns else eh.columns[0]
    ep, bp = float(eh.loc["Price/Earnings", col]), float(eh.loc["Price/Book", col])
    mpe, mpb = round2(1 / ep), round2(1 / bp)
    spy_pe = round2((yf.Ticker("SPY").info or {}).get("trailingPE"))
    if not (8 <= mpe <= 60 and 1 <= mpb <= 12):
        raise ValueError(f"out of range: P/E {mpe}, P/B {mpb}")
    mpcf = None  # P/CF (Dreman Rule 21, added 2026-11-27): same table, same inverse; its own range check so a bad
    try:         # P/CF row never drops the P/E and P/B
        mpcf = round2(1 / float(eh.loc["Price/Cashflow", col]))
        if not (4 <= mpcf <= 60):
            packet["errors"].append(f"market P/CF: out of range: {mpcf}")
            mpcf = None
    except Exception as e:
        packet["errors"].append(f"market P/CF: {type(e).__name__}: {str(e)[:120]}")
        mpcf = None
    packet["market"] = {"pe": mpe, "pb": mpb, "pcf": mpcf, "spy_trailing_pe": spy_pe, "index": "S&P 500 (SPY holdings)",
                        "date": datetime.utcnow().strftime("%Y-%m-%d"), "source": "yfinance SPY equity_holdings (inverse of the yields)"}
except Exception as e:
    packet["errors"].append(f"market P/E: {type(e).__name__}: {str(e)[:120]}")

# ---------- 5. CCXT only for crypto-linked ----------
CRYPTO_TICKERS = {"BTC", "ETH", "COIN", "MSTR", "IBIT", "GBTC", "ETHE", "BITO"}
if TICKER in CRYPTO_TICKERS or TICKER.endswith("-USD"):
    try:
        import ccxt
        coinbase = ccxt.coinbase()
        kraken = ccxt.kraken()
        btc_cb = coinbase.fetch_ticker("BTC/USD")["last"]
        btc_kr = kraken.fetch_ticker("BTC/USD")["last"]
        eth_cb = coinbase.fetch_ticker("ETH/USD")["last"]
        eth_kr = kraken.fetch_ticker("ETH/USD")["last"]
        packet["crypto"] = {
            "btc_coinbase": round2(btc_cb),
            "btc_kraken": round2(btc_kr),
            "btc_spread_pct": round2(abs(btc_cb - btc_kr) / ((btc_cb + btc_kr) / 2) * 100),
            "eth_coinbase": round2(eth_cb),
            "eth_kraken": round2(eth_kr),
            "eth_spread_pct": round2(abs(eth_cb - eth_kr) / ((eth_cb + eth_kr) / 2) * 100),
        }
    except Exception as e:
        packet["errors"].append(f"ccxt: {type(e).__name__}: {str(e)[:120]}")
        packet["crypto"] = None
else:
    packet["crypto"] = None

# ---------- 6. News headlines (Google News RSS, last 30 days; earnings search 100 days; no cap) ----------
import re
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from datetime import timezone
import requests
NEWS_QUERIES = [
    f"{TICKER} stock news",
    f"{company_name}",
    f"{company_name} earnings",
    f"{company_name} activist OR spinoff OR restatement OR auditor",
    f"{company_name} removed from index OR index deletion OR fund redemptions OR fund selling OR stake cut",
]
# a headline counts only if it names the company, or names the ticker as a stock (short tickers like SMP match unrelated news)
news_core = " ".join(re.sub(r"\b(inc|incorporated|corp|corporation|co|company|ltd|limited|plc|llc|lp|sa|nv|ag|se|holdings?|group|class [a-z])\b", " ", re.sub(r"[,.]", " ", company_name), flags=re.I).split())
news_t = re.escape(TICKER)
CRYPTO_TOKENS = {"WETH", "ETH", "BTC", "WBTC", "SOL", "LINK", "UNI", "DOT", "AAVE", "ADA", "XRP", "DOGE", "AVAX", "ARB", "OP",
                 "ATOM", "NEAR", "SUI", "TON", "LTC", "BCH", "ETC", "FIL", "SHIB", "PEPE", "USDC", "USDT", "DAI", "CRV", "MKR",
                 "COMP", "SNX", "LDO", "GRT", "SAND", "MANA", "ALGO", "XLM", "HBAR", "TRX", "BNB", "INJ", "IMX", "STX"}  # tickers that are also crypto tokens
NEWS_CRYPTO = r"\b(crypto\w*|tokens?|ethereum|ether|bitcoin|btc|eth|defi|blockchain|on-?chain|perpetuals?|collateral|stablecoins?|wallets?|airdrop|staking|dex)\b"
NEWS_FIN = r"stocks?|shares|earnings|investors?|price target|target|analysts?|rating|upgrades?|downgrades?|buy|sell|valuation|dividend|quarter|Q[1-4]|guidance|outlook|revenue|sales|profit|CEO|CFO|falls|drops|rises|jumps|gains|slides|surges|plunges|tumbles"
def news_about(title):
    if news_core and re.search(r"\b" + re.escape(news_core) + r"\b", title, re.I):
        return True
    if re.search(r"(\$" + news_t + r"\b|\(" + news_t + r"[):]|:" + news_t + r"\b|\b" + news_t + r"['’]s\b)", title):
        return True
    if not (re.search(r"\b" + news_t + r"\b", title) and re.search(r"\b(" + NEWS_FIN + r")\b", title, re.I)):
        return False
    # a bare ticker that is also a crypto token (WETH = Wrapped Ether) in a crypto headline is not the company, and junk
    # sites post fake old-quarter headlines ("WETH Q1 1996 Earnings"): drop both (Nov 15 2026)
    if TICKER.upper() in CRYPTO_TOKENS and re.search(NEWS_CRYPTO, title, re.I):
        return False
    years = [int(y) for y in re.findall(r"\b(?:Q[1-4]|FY|fiscal(?: year)?) ?((?:19|20)\d\d)\b", title, re.I)]
    return not (years and max(years) < datetime.now(timezone.utc).year - 2)
def news_get(params, tries=4, sleep=time.sleep):
    """Google News search, tried up to 4 times. Several packets built at once can make Google answer
    "429 Too Many Requests" (JBL, Dec 18 2026: 5 packets, 25 searches in 8 seconds), so wait 10, 20, 30 s
    (or Google's own Retry-After, up to 60 s) and try again. The last failure is raised as before."""
    for attempt in range(tries):
        try:
            r = requests.get("https://news.google.com/rss/search", params=params, headers={"User-Agent": "Mozilla/5.0 (ticker-forensics-data packet)"}, timeout=20)
            r.raise_for_status()
            return r
        except Exception as e:
            if attempt == tries - 1:
                raise
            wait = 10 * (attempt + 1)
            retry_after = getattr(getattr(e, "response", None), "headers", {}).get("Retry-After", "")
            if str(retry_after).isdigit():
                wait = min(max(int(retry_after), wait), 60)
            sleep(wait)
def carry_over_news(path, news):
    """All news searches failed: keep the headlines of the last saved packet (labeled with when they were
    collected) instead of saving a packet with no news. JBL, Dec 18 2026: Google answered 503 to every search."""
    try:
        old = json.loads(Path(path).read_text())
        old_news = old.get("news") or {}
        if not old_news.get("items"):
            return news
    except Exception:
        return news
    when = old.get("generated_utc")
    return {**news, "count": len(old_news["items"]), "dropped_not_about_company": old_news.get("dropped_not_about_company", 0),
            "items": old_news["items"], "carried_over_from": when,
            "note": f"Today's news searches all failed; these headlines are from the earlier packet built {when} UTC"}
news_items = []
news_seen = set()
news_dropped = 0
news_tries = 4
news_failed = 0
for query in NEWS_QUERIES:
    news_days = 100 if query == f"{company_name} earnings" else 30  # the last quarterly report is often more than 30 days old
    news_cutoff = datetime.now(timezone.utc) - timedelta(days=news_days)
    try:
        r = news_get({"q": query + f" when:{news_days}d", "hl": "en-US", "gl": "US", "ceid": "US:en"}, tries=news_tries)
        root = ET.fromstring(r.content)
        for it in root.iter("item"):
            title = (it.findtext("title") or "").strip()
            link = it.findtext("link") or ""
            pub = it.findtext("pubDate") or ""
            source = (it.findtext("source") or "").strip()
            if source and title.endswith(" - " + source):
                title = title[: -len(" - " + source)]
            try:
                dt = parsedate_to_datetime(pub)
            except Exception:
                dt = None
            if dt is not None and dt < news_cutoff:
                continue
            key = re.sub(r"\s+", " ", title.lower()).strip()
            if key == "" or key in news_seen:
                continue
            if not news_about(title):
                news_dropped += 1
                continue
            news_seen.add(key)
            news_items.append({"date": dt.strftime("%Y-%m-%d") if dt else None, "source": source, "title": title, "link": link, "query": query})
    except Exception as e:
        packet["errors"].append(f"news ({query}): can not verify news after {news_tries} tr{'ies' if news_tries > 1 else 'y'}: {type(e).__name__}: {str(e)[:120]}")
        news_failed += 1
        news_tries = 1  # Google is down or blocking: don't wait another minute on each search (8-minute packet, JBL Dec 18)
news_items.sort(key=lambda x: x["date"] or "", reverse=True)
packet["news"] = {"source": "Google News RSS", "window": "last 30 days (earnings search: last 100 days)", "queries": NEWS_QUERIES, "count": len(news_items), "dropped_not_about_company": news_dropped, "items": news_items}
if news_failed == len(NEWS_QUERIES):
    packet["news"] = carry_over_news(OUT_PATH, packet["news"])
# ---------- 7. Latest earnings press release (8-K item 2.02, exhibit EX-99.1) ----------
# Foreign filers announce results on a 6-K instead, which has no item numbers, so the 6-K's own documents are read
RESULTS_RE = (r"financial results|(?:results|report) for the (?:first|second|third|fourth|full|quarter|half|three|six|nine|twelve)|"
              r"(?:first|second|third|fourth)[- ]quarter (?:\d{4} )?(?:and (?:full[- ]year|half[- ]year) (?:\d{4} )?)?(?:financial )?results|"
              r"\b(?:q[1-4]|half[- ]year|interim|full[- ]year|quarterly) (?:\d{4} )?(?:financial )?(?:results|report)\b|earnings release")

def foreign_results_6k(cik, forms, dates, accns, cutoff, limit=10):
    """Newest 6-K in the window whose main document or EX-99 exhibit reads as a results announcement.
    Returns (filed date, accession, document href) or (None, None, None)."""
    import requests, html as _h
    email = os.environ.get("SEC_IDENTITY_EMAIL", "user@example.com")
    ua = {"User-Agent": f"qanicuq {email}"}
    tried = 0
    for i, form in enumerate(forms):
        d = dates[i] if i < len(dates) else ""
        if form != "6-K" or d < cutoff:
            continue
        tried += 1
        if tried > limit:
            break
        accn = accns[i]
        idx = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn.replace('-', '')}/{accn}-index.htm"
        try:
            rows = re.findall(r"<tr\b[^>]*>.*?</tr>", requests.get(idx, headers=ua, timeout=30).text, flags=re.S | re.I)
        except Exception:
            continue
        docs = []
        for row in rows:
            m = re.search(r"""href\s*=\s*["']([^"']+\.htm[l]?)["']""", row, flags=re.I)
            plain = _h.unescape(re.sub(r"<[^>]+>", " ", row))
            # FRO attaches its results as EX-1, not EX-99 (Nov 14 2026)
            if m and re.search(r"\b(?:6-K|EX-99[.0-9]*|EX-1(?:\.[0-9]+)?)\b", plain):
                docs.append((m.group(1), plain))
        for href, desc in docs[:3]:
            url = href[len("/ix?doc="):] if href.startswith("/ix?doc=") else href
            url = "https://www.sec.gov" + url if url.startswith("/") else url
            if re.search(RESULTS_RE, desc.lower()):
                return d, accn, href
            try:
                head = requests.get(url, headers=ua, timeout=30).text
            except Exception:
                continue
            text = re.sub(r"\s+", " ", _h.unescape(re.sub(r"<[^>]+>", " ", head))).lower()[:6000]
            # skip the legal boilerplate: "expected financial results, are forward-looking statements" made a loan
            # announcement read as results (NBIS 6-K of 2026-10-22, the Citi facility)
            text = re.split(r"forward[- ]looking statement|safe harbor|cautionary (?:note|statement)", text)[0]
            if re.search(RESULTS_RE, text):
                return d, accn, href
    return None, None, None

packet["earnings_release"] = None
try:
    from edgar import Company as _Co
    er_cik = int(_Co(TICKER).cik)
    er_sub = sec_get(f"https://data.sec.gov/submissions/CIK{er_cik:010d}.json")
    er_rec = er_sub.get("filings", {}).get("recent", {})
    er_forms = er_rec.get("form") or []
    er_dates = er_rec.get("filingDate") or []
    er_items_list = er_rec.get("items") or []
    er_accns = er_rec.get("accessionNumber") or []
    er_cutoff = str(datetime.utcnow().date() - timedelta(days=120))
    er_filed = None
    er_accn = None
    for er_i, er_form in enumerate(er_forms):
        er_date = er_dates[er_i] if er_i < len(er_dates) else ""
        er_items_text = str(er_items_list[er_i]) if er_i < len(er_items_list) else ""
        if er_form == "8-K" and "2.02" in er_items_text and er_date >= er_cutoff:
            er_filed = er_date
            er_accn = er_accns[er_i] if er_i < len(er_accns) else ""
            break
    er_kind, er_href_pre = "8-K item 2.02", None
    if not er_filed and FOREIGN_FORM:
        er_filed, er_accn, er_href_pre = foreign_results_6k(er_cik, er_forms, er_dates, er_accns, er_cutoff)
        er_kind = "6-K results announcement"
    if not er_filed:
        er_msg = f"earnings release: no {er_kind} filed in the last 120 days"
        # a company with a pending merger often stops issuing earnings releases (e.g. IMXI after its Western Union deal)
        er_merger = next((s for s in (packet.get("governance") or {}).get("special_situations") or []
                          if s.get("form") in ("DEFM14A", "PREM14A")), None)
        if er_merger:
            er_msg += (f" (merger proxy {er_merger['form']} filed {er_merger['date']}: companies with a pending merger"
                       f" often stop issuing earnings releases, so this may be expected)")
        # some small companies (e.g. WETH) never file an earnings release: their results come only in the 10-Q/10-K,
        # so the newest of those is recorded for the worker's stale-numbers check (Nov 15 2026)
        er_docs = er_rec.get("primaryDocument") or []
        er_q = next((i for i, f in enumerate(er_forms) if f in ("10-Q", "10-K", "10-KT")), None)
        if er_q is not None and not FOREIGN_FORM:
            er_q_accn = er_accns[er_q] if er_q < len(er_accns) else ""
            er_q_doc = er_docs[er_q] if er_q < len(er_docs) else ""
            packet["latest_results_filing"] = {
                "form": er_forms[er_q], "filed": er_dates[er_q] if er_q < len(er_dates) else None,
                "url": f"https://www.sec.gov/Archives/edgar/data/{er_cik}/{er_q_accn.replace('-', '')}/{er_q_doc}"}
            lrf = packet["latest_results_filing"]
            packet["notes"].append(er_msg + f". This company reports its results only in its 10-Q/10-K"
                                   f" filings; the newest is the {lrf['form']} filed {lrf['filed']} ({lrf['url']}),"
                                   " which is used to check whether the report's figures are out of date.")
        else:
            packet["errors"].append(er_msg)
    else:
        er_accn_nd = er_accn.replace("-", "")
        er_index_url = f"https://www.sec.gov/Archives/edgar/data/{er_cik}/{er_accn_nd}/{er_accn}-index.htm"
        import requests
        import html
        er_email = os.environ.get("SEC_IDENTITY_EMAIL", "user@example.com")
        er_idx_resp = requests.get(er_index_url, headers={"User-Agent": f"qanicuq {er_email}"}, timeout=30)
        er_idx_resp.raise_for_status()
        er_href = None
        er_href_fallback = None
        er_href_ex1 = None
        er_main = None  # the filing's own 6-K document (on a 6-K usually just a cover letter)
        for er_row in re.findall(r"<tr\b[^>]*>.*?</tr>", er_idx_resp.text, flags=re.S | re.I):
            er_tds = re.findall(r"<td\b[^>]*>(.*?)</td>", er_row, flags=re.S | re.I)
            er_texts = []
            for er_td in er_tds:
                er_plain = re.sub(r"<[^>]+>", " ", er_td)
                er_plain = html.unescape(er_plain).replace("\xa0", " ")
                er_plain = re.sub(r"\s+", " ", er_plain).strip()
                er_texts.append(er_plain)
            er_m = re.search(r"""href\s*=\s*["']([^"']+)["']""", er_row, flags=re.I)
            er_row_href = er_m.group(1) if er_m else None
            if not er_row_href:
                continue
            if any(t == "6-K" for t in er_texts):
                er_main = er_row_href
            if any(t == "EX-99.1" for t in er_texts):
                er_href = er_row_href
                break
            if er_href_fallback is None and any(t.startswith("EX-99") for t in er_texts):
                er_href_fallback = er_row_href
            # FRO's 6-K carries its results release as EX-1 (Nov 14 2026); used only when there is no EX-99
            if er_href_ex1 is None and any(re.fullmatch(r"EX-1(?:\.[0-9]+)?", t) for t in er_texts):
                er_href_ex1 = er_row_href
        if er_href is None:
            er_href = er_href_fallback or er_href_ex1
        # a 6-K: the document that read as a results announcement, unless that was only the cover letter pointing to an
        # attached EX-99 press release (NBIS, DHT, WIT, NAT): then keep the release. Nokia puts it in the 6-K itself.
        if er_href_pre and not (er_href and er_href_pre == er_main):
            er_href = er_href_pre
        if not er_href:
            packet["errors"].append(f"earnings release: no EX-99 exhibit in {er_index_url}")
        else:
            if er_href.startswith("/ix?doc="):
                er_href = er_href[len("/ix?doc="):]
            if er_href.startswith("/"):
                er_href = "https://www.sec.gov" + er_href
            er_ex = requests.get(er_href, headers={"User-Agent": f"qanicuq {er_email}"}, timeout=30)
            er_ex.raise_for_status()
            er_text = er_ex.text
            er_text = re.sub(r"<script\b[^>]*>.*?</script>", " ", er_text, flags=re.S | re.I)
            er_text = re.sub(r"<style\b[^>]*>.*?</style>", " ", er_text, flags=re.S | re.I)
            er_text = re.sub(r"<br\s*/?>", "\n", er_text, flags=re.I)
            er_text = re.sub(r"</p\s*>", "\n", er_text, flags=re.I)
            er_text = re.sub(r"</div\s*>", "\n", er_text, flags=re.I)
            er_text = re.sub(r"</tr\s*>", "\n", er_text, flags=re.I)
            er_text = re.sub(r"</h[1-6]\s*>", "\n", er_text, flags=re.I)
            er_text = re.sub(r"</td\s*>", " | ", er_text, flags=re.I)
            er_text = re.sub(r"</th\s*>", " | ", er_text, flags=re.I)
            er_text = re.sub(r"<[^>]+>", " ", er_text)
            er_text = html.unescape(er_text)
            er_text = er_text.replace("\xa0", " ")
            er_lines = []
            for er_line in er_text.split("\n"):
                er_line = re.sub(r" +", " ", er_line).strip()
                if er_line == "" or set(er_line) <= {"|", " "}:
                    continue
                er_lines.append(er_line)
            er_text = "\n".join(er_lines)
            packet["earnings_release"] = {
                "source": "SEC 8-K item 2.02, exhibit EX-99.1 (company press release)" if not er_href_pre
                          else "SEC 6-K results announcement (foreign filer)",
                "filed": er_filed,
                "accession": er_accn,
                "index_url": er_index_url,
                "url": er_href,
                "chars_total": len(er_text),
                "truncated": True if len(er_text) > 400000 else False,
                "text": er_text[:400000],
            }
except Exception as e:
    packet["errors"].append(f"earnings release: {type(e).__name__}: {str(e)[:120]}")
if FOREIGN_FORM and packet.get("earnings_release") and (quote_price or last_close):
    rel_shares, rel_date = release_share_count(packet["earnings_release"].get("text"))
    if rel_shares and (sec_shares_date is None or rel_date > sec_shares_date):
        sec_market_cap = round2(rel_shares * (quote_price or last_close))
        packet["sec_shares_basis"] = (f"{rel_shares:,} shares outstanding on {rel_date}, all share classes, from the 6-K"
                                      f" results release filed {packet['earnings_release'].get('filed')}"
                                      + (f" (newer than the annual report's count of {sec_shares_date})" if sec_shares_date else ""))
        cc = packet["cross_check"]
        cc["matches"] = [e for e in cc["matches"] if e.get("field") != "market_cap"]
        cc["mismatches"] = [e for e in cc["mismatches"] if e.get("field") != "market_cap"]
        packet["errors"] = [e for e in packet["errors"] if not e.startswith("cross_check missing market_cap")]
        compare_field("market_cap", yf_market_cap, sec_market_cap, 5)
# results released but the 10-Q not filed yet: SEC's 4 quarters stop one quarter short, while yfinance (and the page's
# Webull figures) may already count the new quarter. Roll SEC's window forward with the release's own figures, checked
# against SEC's year-ago quarter, and record it so the worker compares Webull with the window Webull covers (NVDA, Nov 19 2026)
_er = packet.get("earnings_release") or {}
if not FOREIGN_FORM and _er.get("text") and sec_q:
    rolled = {}
    if sec_q.get("rev") and sec_rev_sum is not None:
        v, how = roll_ttm(_er["text"], sec_q["rev"], "revenue")
        if v is not None:
            rolled.update(revenue_4q_sum=round2(v), revenue_base_end=sec_q["rev"][-1][0], revenue_how=how)
    if sec_q.get("eps") and isinstance(sec_pe, (int, float)) and (quote_price or last_close):
        v, how = roll_ttm(_er["text"], sec_q["eps"], "eps")
        if v is not None and v > 0:
            rolled.update(eps_4q_sum=round(v, 4), pe=round2((quote_price or last_close) / v),
                          eps_base_end=sec_q["eps"][-1][0], eps_how=how)
    if rolled:
        rolled["release_filed"] = _er.get("filed")
        cc = packet["cross_check"]
        cc["sec_rolled"] = rolled
        for field in ("pe", "revenue_4q_sum"):
            for e in [e for e in cc["mismatches"] if e.get("field") == field and field in rolled]:
                d = pct_diff(e[FEED], rolled[field])
                if d is not None and d <= (5 if field == "pe" else 2):  # same 5% P/E limit as compare_field
                    cc["mismatches"].remove(e)
                    cc["matches"].append({**e, "sec_rolled": rolled[field], "pct_diff_rolled": round2(d),
                                          "basis": f"{FEED} already counts the quarter in the earnings release; matches SEC's "
                                                   "4 quarters rolled forward one quarter with that release (see sec_rolled)"})
# a new listing hasn't filed enough with the SEC yet: those gaps are expected, not errors (the worker still holds the trigger)
if packet.get("new_listing"):
    _gap = lambda e: e.startswith("sec facts: fewer than 4 quarters") or (e.startswith("cross_check missing ") and e.endswith("sec=None"))
    packet["new_listing"]["expected_gaps"] = [e for e in packet["errors"] if _gap(e)]
    packet["errors"] = [e for e in packet["errors"] if not _gap(e)]
with open(OUT_PATH, "w") as f:
    json.dump(packet, f, separators=(",", ":"), default=str)

size_kb = OUT_PATH.stat().st_size / 1024
print(f"Wrote {OUT_PATH} ({size_kb:.2f} KB)")
print(f"News headlines: {packet.get('news', {}).get('count', 0)}")
print(f"Earnings release: {(packet.get('earnings_release') or {}).get('filed', 'none')} ({(packet.get('earnings_release') or {}).get('chars_total', 0)} chars)")
print(f"Mismatches: {len(packet['cross_check']['mismatches'])}, Errors: {len(packet['errors'])}")
if packet["errors"]:
    print("Errors:", packet["errors"])
