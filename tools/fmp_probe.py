"""TEMPORARY (delete after use): which FMP 'stable' endpoints does this plan allow? Saves status + a small sample."""
import json, os, time
from datetime import date, timedelta
import requests

KEY = os.environ["FMP_API_KEY"]
T = date.today()
F = lambda d: str(T - timedelta(days=d))
EP = {
 "treasury_rates": ("treasury-rates", {"from": F(10), "to": str(T)}),
 "quote_IRX": ("quote", {"symbol": "^IRX"}),
 "quote_GSPC": ("quote", {"symbol": "^GSPC"}),
 "quote_SPY": ("quote", {"symbol": "SPY"}),
 "batch_quote": ("batch-quote", {"symbols": "AAPL,MSFT,QLD"}),
 "batch_quote_short": ("batch-quote-short", {"symbols": "AAPL,MSFT"}),
 "eod_full_QLD": ("historical-price-eod/full", {"symbol": "QLD", "from": F(20)}),
 "eod_nonsplit_QLD": ("historical-price-eod/non-split-adjusted", {"symbol": "QLD", "from": F(20)}),
 "eod_divadj_QLD": ("historical-price-eod/dividend-adjusted", {"symbol": "QLD", "from": F(20)}),
 "eod_light_SPY": ("historical-price-eod/light", {"symbol": "SPY", "from": F(10)}),
 "eod_full_IRX": ("historical-price-eod/full", {"symbol": "^IRX", "from": F(10)}),
 "intraday_30m_QLD": ("historical-chart/30min", {"symbol": "QLD", "from": F(3), "to": str(T)}),
 "earnings_calendar": ("earnings-calendar", {"from": str(T), "to": str(T + timedelta(days=14))}),
 "earnings_AAPL": ("earnings", {"symbol": "AAPL", "limit": 4}),
 "dividends_AAPL": ("dividends", {"symbol": "AAPL", "limit": 4}),
 "dividends_calendar": ("dividends-calendar", {"from": str(T), "to": str(T + timedelta(days=14))}),
 "splits_AAPL": ("splits", {"symbol": "AAPL"}),
 "holidays_NYSE": ("holidays-by-exchange", {"exchange": "NYSE"}),
 "market_hours_NYSE": ("exchange-market-hours", {"exchange": "NYSE"}),
 "etf_holdings_SPY": ("etf/holdings", {"symbol": "SPY"}),
 "etf_info_SPY": ("etf/info", {"symbol": "SPY"}),
 "sector_pe": ("sector-pe-snapshot", {"date": F(1)}),
 "ratios_ttm_SPY": ("ratios-ttm", {"symbol": "SPY"}),
 "key_metrics_ttm_SPY": ("key-metrics-ttm", {"symbol": "SPY"}),
 "sp500_constituents": ("sp500-constituent", {}),
 "options_chain": ("options-chain", {"symbol": "AAPL"}),
 "profile_AAPL": ("profile", {"symbol": "AAPL"}),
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
        sample = body[:3] if isinstance(body, list) else body
        s = json.dumps(sample)[:1500]
        out[name] = {"status": r.status_code, "rows": n, "sample": s.replace(KEY, "***"),
                     "limit_headers": {k: v for k, v in r.headers.items() if "limit" in k.lower() or "remaining" in k.lower()}}
    except Exception as e:
        out[name] = {"error": type(e).__name__}
os.makedirs("probe_out", exist_ok=True)
json.dump(out, open("probe_out/fmp_probe.json", "w"), indent=1)
for k, v in out.items():
    print(k, v.get("status"), v.get("rows"))
