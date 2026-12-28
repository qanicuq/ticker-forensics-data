# Cheap Options Scan
Run: 2026-12-28 11:40 EST

| Ticker | Spot | Exp | Days | Strike | Call | Put | IV | HV10 | HV20 | HV50 | HV100 | Ratio | IV pct | Your list | Earnings unk |
|--------|------|-----|------|--------|------|-----|----|------|------|------|-------|-------|--------|-----------|--------------|
| NVDA | 140.69 | 2027-01-29 | 32 | 140.0 | 8.75 | 7.45 | 0.4891 | 0.7439 | 0.6939 | 0.9225 | 0.6965 | 0.7048 | 75 |  |  |
| F | 12.5 | 2027-01-29 | 32 | 12.5 | 0.48 | 0.43 | 0.3101 | 0.3293 | 0.4436 | 0.3654 | 0.339 | 0.9418 | 15 |  |  |
| GOOG | 284.28 | 2027-01-29 | 32 | 285.0 | 10.72 | 10.18 | 0.3115 | 0.321 | 0.4015 | 0.4586 | 0.3555 | 0.9702 | 16 |  |  |
| GOOGL | 288.5 | 2027-01-29 | 32 | 290.0 | 10.7 | 10.97 | 0.3179 | 0.3245 | 0.4078 | 0.4759 | 0.37 | 0.9798 | 15 |  |  |
| PLTR | 205.24 | 2027-01-29 | 32 | 205.0 | 10.8 | 9.9 | 0.4279 | 0.4184 | 0.4655 | 0.6071 | 0.5366 | 1.0229 | 2 |  |  |
| SNDK | 86.34 | 2027-01-29 | 32 | 85.0 | 9.35 | 7.85 | 0.8512 | 0.8102 | 0.9476 | 1.2404 | 1.0314 | 1.0506 | 17 |  |  |
| WMT | 124.63 | 2027-01-29 | 32 | 125.0 | 3.42 | 3.2 | 0.2251 | 0.1693 | 0.1691 | 0.2111 | 0.2618 | 1.3312 | 8 |  |  |
| AMZN | 273.17 | 2027-01-29 | 32 | 275.0 | 9.02 | 9.75 | 0.2905 | 0.2175 | 0.2414 | 0.3792 | 0.3178 | 1.3356 | 5 |  |  |

Cheap ratio = option-implied move ÷ the LOWEST of the stock's actual moves over the last 10, 20, 50 and 100 trading days (McMillan). Under 0.75 = unusually cheap. IV pct = where today's option prices sit in the stock's own past year (tastytrade; 0 = cheapest); alerts need it at 25 or below. Not advice; when you buy an option, the most you can lose is what you paid.

Alerts also need the ratio to stay under 0.75 with the stock's single biggest move day removed, so one news jump can't make an option look cheap.

Expiration = the one closest to 30 days out (20 to 45). If that one fails a check, the closest monthly expiration in the same window is tried. Earnings unk = Y means no source gave the next earnings date: check it before buying.

Track record: 17 alerts logged, none expired yet. Full log: cheap_options_alerts.csv

Option prices, stock price, open interest and earnings dates: tastytrade. Price history, the 3-month Treasury rate and backup earnings dates: FMP. Yahoo only as a backup.
