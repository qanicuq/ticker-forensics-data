# SHOE / JBL rebuild

pytest: 140 passed in 1.85s

## SHOE (built 2026-11-30T14:07:22Z)
```json
{
 "cross_check": {
  "matches": [
   {
    "field": "last_price",
    "source": "yfinance",
    "value": 11.34
   },
   {
    "field": "check_price",
    "source": "yfinance quote",
    "value": 11.34
   },
   {
    "field": "market_cap",
    "yfinance": 308264480.0,
    "sec": 308264462.1,
    "pct_diff": 0.0
   },
   {
    "field": "pe",
    "yfinance": 12.89,
    "sec": 12.89,
    "pct_diff": 0.0
   },
   {
    "field": "revenue_4q_sum",
    "yfinance": 1106260000.0,
    "sec": 1106260000.0,
    "pct_diff": 0.0
   }
  ],
  "mismatches": []
 },
 "errors": [],
 "notes": [
  "Yahoo's quote data had no 12-month EPS or P/E, so Yahoo's P/E was worked out from its last 4 quarterly diluted EPS (total $0.8800): $11.34 / $0.8800 = 12.89."
 ]
}
```

## JBL (built 2026-11-30T14:07:34Z)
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
