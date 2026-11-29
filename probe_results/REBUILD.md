# LEU / VECO / JBL rebuild

pytest: 123 passed in 1.01s

## LEU (built 2026-11-29T15:28:52Z)
```json
{
 "cross_check": {
  "matches": [
   {
    "field": "last_price",
    "source": "yfinance",
    "value": 85.43
   },
   {
    "field": "check_price",
    "source": "yfinance quote",
    "value": 85.43
   },
   {
    "field": "market_cap",
    "yfinance": 1761434240.0,
    "sec": 1761434183.5,
    "pct_diff": 0.0,
    "basis": "SEC share count: cover-page shares outstanding on 2026-11-01, all share classes, from the 10-Q filed 2026-11-05"
   },
   {
    "field": "pe",
    "yfinance": 25.35,
    "sec": 25.35,
    "pct_diff": 0.0
   },
   {
    "field": "revenue_4q_sum",
    "yfinance": 454500000.0,
    "sec": 454500000.0,
    "pct_diff": 0.0
   }
  ],
  "mismatches": []
 },
 "errors": [],
 "notes": []
}
```

## VECO (built 2026-11-29T15:29:01Z)
```json
{
 "cross_check": {
  "matches": [
   {
    "field": "last_price",
    "source": "yfinance",
    "value": 38.2
   },
   {
    "field": "check_price",
    "source": "yfinance quote",
    "value": 38.2
   },
   {
    "field": "market_cap",
    "yfinance": 2335554048.0,
    "sec": 2335553997.4,
    "pct_diff": 0.0
   },
   {
    "field": "pe",
    "yfinance": 88.84,
    "sec": 93.17,
    "pct_diff": 4.65
   },
   {
    "field": "revenue_4q_sum",
    "yfinance": 726223000.0,
    "sec": 726223000.0,
    "pct_diff": 0.0
   }
  ],
  "mismatches": []
 },
 "errors": [],
 "notes": []
}
```

## JBL (built 2026-11-29T15:29:11Z)
```json
{
 "cross_check": {
  "matches": [
   {
    "field": "last_price",
    "source": "yfinance",
    "value": 235.91
   },
   {
    "field": "check_price",
    "source": "yfinance quote",
    "value": 235.91
   },
   {
    "field": "market_cap",
    "yfinance": 24292708352.0,
    "sec": 24292707217.7,
    "pct_diff": 0.0
   },
   {
    "field": "pe",
    "yfinance": 23.4,
    "sec": 24.2,
    "pct_diff": 3.31
   },
   {
    "field": "revenue_4q_sum",
    "yfinance": 35954000000.0,
    "sec": 35954000000.0,
    "pct_diff": 0.0
   }
  ],
  "mismatches": []
 },
 "errors": [],
 "notes": []
}
```
