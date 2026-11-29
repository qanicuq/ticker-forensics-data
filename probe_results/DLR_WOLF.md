# DLR / WOLF probe

pytest: 118 passed in 1.20s

## DLR (built 2026-11-29T14:04:14Z)
```json
{
 "cross_check": {
  "matches": [
   {
    "field": "last_price",
    "source": "yfinance",
    "value": 167.16
   },
   {
    "field": "check_price",
    "source": "yfinance quote",
    "value": 167.16
   },
   {
    "field": "market_cap",
    "yfinance": 64355078144.0,
    "sec": 63240943068.24,
    "pct_diff": 1.76,
    "basis": "SEC share count: cover-page shares outstanding on 2026-10-27, from the 10-Q for the period ending 2026-09-30 (SEC's data feed's newest count is from 2026-04-29)"
   },
   {
    "field": "pe",
    "yfinance": 70.53,
    "sec": 70.53,
    "pct_diff": 0.0
   },
   {
    "field": "revenue_4q_sum",
    "yfinance": 7080731136.0,
    "sec": 7096302000.0,
    "pct_diff": 0.22
   }
  ],
  "mismatches": []
 },
 "errors": [],
 "notes": [
  "yfinance's quarterly revenue skips a quarter (2026-09-30, 2026-03-31, 2025-12-31, 2025-09-30), so its 4 quarters were not added up; used Yahoo's own 12-month revenue (7,080,731,136) instead.",
  "SEC's data feed for EarningsPerShareDiluted ends 2026-03-31, before the newest 10-Q (period ending 2026-09-30); the 12 months ending 2026-09-30 were read from that filing's own XBRL file.",
  "SEC's data feed for Revenues ends 2026-03-31, before the newest 10-Q (period ending 2026-09-30); the 12 months ending 2026-09-30 were read from that filing's own XBRL file."
 ],
 "sec_shares_basis": "cover-page shares outstanding on 2026-10-27, from the 10-Q for the period ending 2026-09-30 (SEC's data feed's newest count is from 2026-04-29)"
}
```

## WOLF (built 2026-11-29T14:04:27Z)
```json
{
 "cross_check": {
  "matches": [
   {
    "field": "last_price",
    "source": "yfinance",
    "value": 18.63
   },
   {
    "field": "check_price",
    "source": "yfinance quote",
    "value": 18.63
   },
   {
    "field": "market_cap",
    "yfinance": 998230400.0,
    "sec": 998230387.14,
    "pct_diff": 0.0
   },
   {
    "field": "pe",
    "note": "last 4 quarters EPS negative, P/E not meaningful",
    "yfinance": null
   },
   {
    "field": "revenue_4q_sum",
    "yfinance": 623300000.0,
    "sec": 623300000.0,
    "pct_diff": 0.0
   }
  ],
  "mismatches": []
 },
 "errors": [],
 "notes": [],
 "sec_shares_basis": null
}
```
