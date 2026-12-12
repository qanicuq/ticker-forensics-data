"""TEMPORARY branch test (delete before merge): Diamond Screen prices, FMP first vs Yahoo only, on the real ticker list."""
import io, json, os, sys, time, zipfile, contextlib
from pathlib import Path
import diamond_screen as ds

lst = json.load(open("sec/company_tickers_exchange.json"))
universe = {}
for cik, name, ticker, exch in lst["data"]:
    if exch in ("Nasdaq", "NYSE", "CBOE") and "-" not in ticker and cik not in universe:
        universe[cik] = (ticker, name, exch)
zpath = Path("companyfacts.zip")
with ds.sec_get("https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip", stream=True, timeout=300) as r:
    with open(zpath, "wb") as f:
        for chunk in r.iter_content(1 << 20):
            f.write(chunk)
passed = []
with zipfile.ZipFile(zpath) as z:
    for cik, (ticker, name, exch) in universe.items():
        try:
            facts = json.loads(z.read(f"CIK{cik:010d}.json")).get("facts", {})
        except KeyError:
            continue
        if "us-gaap" not in facts:
            continue
        try:
            f, why = ds.fundamentals(facts)
        except Exception:
            f = None
        if f:
            passed.append(ticker)
zpath.unlink()
tickers = sorted(passed)
print("tickers:", len(tickers))

def run():
    buf = io.StringIO(); t0 = time.time()
    with contextlib.redirect_stdout(buf):
        out = ds.get_prices(tickers)
    return out, buf.getvalue(), round(time.time() - t0, 1)

fmp, fmp_log, fmp_secs = run()
key = os.environ.pop("FMP_API_KEY", None)
assert key, "FMP key missing"
yah, yah_log, yah_secs = run()

both = sorted(set(fmp) & set(yah))
rows = []
for t in both:
    a, b = fmp[t], yah[t]
    rows.append({"t": t, "fmp": a, "yahoo": b,
                 "close_pct": abs(a[0] - b[0]) / b[0] * 100,
                 "same_date": a[1] == b[1],
                 "vol_pct": abs(a[2] - b[2]) / b[2] * 100 if b[2] else None,
                 "low_pct": (abs(a[3] - b[3]) / b[3] * 100) if (a[3] and b[3]) else None,
                 "low_none_match": (a[3] is None) == (b[3] is None)})
def worst(k, n=8):
    return [(r["t"], round(r[k], 3)) for r in sorted([r for r in rows if r[k] is not None], key=lambda r: -r[k])[:n]]
res = {"tickers": len(tickers), "fmp_run": {"got": len(fmp), "log": fmp_log.strip(), "secs": fmp_secs},
       "yahoo_only_run": {"got": len(yah), "log": yah_log.strip(), "secs": yah_secs},
       "only_fmp_run": sorted(set(fmp) - set(yah)), "only_yahoo_run": sorted(set(yah) - set(fmp)),
       "compared": len(rows),
       "close_within_0.5pct": sum(r["close_pct"] <= 0.5 for r in rows),
       "same_last_date": sum(r["same_date"] for r in rows),
       "dates_fmp": sorted({fmp[t][1] for t in fmp}), "dates_yahoo": sorted({yah[t][1] for t in yah}),
       "vol_within_10pct": sum(1 for r in rows if r["vol_pct"] is not None and r["vol_pct"] <= 10),
       "low_within_1pct": sum(1 for r in rows if r["low_pct"] is not None and r["low_pct"] <= 1),
       "low_none_mismatch": [r["t"] for r in rows if not r["low_none_match"]],
       "worst_close": worst("close_pct"), "worst_vol": worst("vol_pct"), "worst_low": worst("low_pct"),
       "sample": {t: {"fmp": fmp[t], "yahoo": yah[t]} for t in both[:5]}}
os.makedirs("fmp_test_out", exist_ok=True)
json.dump(res, open("fmp_test_out/diamond_prices.json", "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "sample"}, indent=1)[:4000])
