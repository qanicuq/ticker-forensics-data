"""TEMPORARY (delete after use): which FMP 'stable' endpoints does this plan allow? Saves status + a small sample."""
import json, os, time
from datetime import date, timedelta
import requests

KEY = os.environ["FMP_API_KEY"]
T = date.today()
F = lambda d: str(T - timedelta(days=d))
EP = {
 "intraday_1m_SPY": ("historical-chart/1min", {"symbol": "SPY", "from": F(3), "to": str(T)}),
 "intraday_5m_SPY": ("historical-chart/5min", {"symbol": "SPY", "from": F(3), "to": str(T)}),
 "holidays_NYSE_all": ("holidays-by-exchange", {"exchange": "NYSE", "from": F(5), "to": str(T + timedelta(days=400))}),
 "holidays_NYSE_noargs": ("holidays-by-exchange", {"exchange": "NYSE"}),
 "quote_AAPL": ("quote", {"symbol": "AAPL"}),
 "quote_short_AAPL": ("quote-short", {"symbol": "AAPL"}),
 "aftermarket_quote": ("aftermarket-quote", {"symbol": "AAPL"}),
 "earnings_calendar_one": ("earnings-calendar", {"from": str(T), "to": str(T + timedelta(days=60))}),
 "eod_full_BRKB": ("historical-price-eod/full", {"symbol": "BRK-B", "from": F(5)}),
 "eod_full_divadj_KO": ("historical-price-eod/dividend-adjusted", {"symbol": "KO", "from": F(200)}),
 "eod_full_KO": ("historical-price-eod/full", {"symbol": "KO", "from": F(200)}),
 "batch_eod": ("eod-bulk", {"date": F(1)}),
}
out = {}
for name, (path, params) in EP.items():
    time.sleep(0.3)
    try:
        r = requests.get("https://financialmodelingprep.com/stable/" + path, params=params,
                         headers={"apikey": KEY}, timeout=60)
        try:
            body = r.json()
        except Exception:
            body = r.text[:300]
        n = len(body) if isinstance(body, list) else None
        sample = (body if name.startswith(("holidays", "quote")) else body[:3]) if isinstance(body, list) else body
        if name == "earnings_calendar_one" and isinstance(body, list):
            sample = [x for x in body if x.get("symbol") in ("ORCL", "ADBE", "MU", "FDX", "NKE", "COST", "LEN", "ACN")][:6]
        if name.startswith("eod_full") and "KO" in name and isinstance(body, list):
            sample = [x for x in body if x["date"][:7] in ("2026-09", "2026-11", "2026-12")][:2] + body[-1:]
        s = json.dumps(sample)[:3000]
        out[name] = {"status": r.status_code, "rows": n, "sample": s.replace(KEY, "***"),
                     "limit_headers": {k: v for k, v in r.headers.items() if "limit" in k.lower() or "remaining" in k.lower()}}
    except Exception as e:
        out[name] = {"error": type(e).__name__}
os.makedirs("probe_out", exist_ok=True)
json.dump(out, open("probe_out/fmp_probe.json", "w"), indent=1)
for k, v in out.items():
    print(k, v.get("status"), v.get("rows"))
