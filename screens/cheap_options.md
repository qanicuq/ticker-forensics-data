# Cheap Options Scan
Run: 2026-12-29 11:38 EST

| Ticker | Spot | Exp | Days | Strike | Call | Put | IV | HV10 | HV20 | HV50 | HV100 | Ratio | IV pct | Your list | Earnings unk |
|--------|------|-----|------|--------|------|-----|----|------|------|------|-------|-------|--------|-----------|--------------|
| NVDA | 140.94 | 2027-01-29 | 31 | 140.0 | 8.45 | 6.92 | 0.4706 | 0.706 | 0.6904 | 0.9225 | 0.6964 | 0.6816 | 70 |  |  |
| F | 12.5 | 2027-01-29 | 31 | 12.5 | 0.48 | 0.43 | 0.3154 | 0.3218 | 0.443 | 0.3645 | 0.3368 | 0.9801 | 15 |  |  |
| GOOGL | 286.2 | 2027-01-29 | 31 | 285.0 | 11.97 | 9.55 | 0.3237 | 0.3228 | 0.3182 | 0.4734 | 0.3696 | 1.0173 | 21 |  |  |
| SNDK | 86.19 | 2027-01-29 | 31 | 85.0 | 9.15 | 7.6 | 0.8431 | 0.8097 | 0.9287 | 1.2341 | 1.0264 | 1.0413 | 15 |  |  |
| PLTR | 209.01 | 2027-01-29 | 31 | 210.0 | 10.15 | 10.43 | 0.4234 | 0.3583 | 0.4474 | 0.5818 | 0.5356 | 1.1817 | 1 |  |  |
| AMZN | 273.18 | 2027-01-29 | 31 | 275.0 | 8.65 | 9.3 | 0.2821 | 0.2195 | 0.2353 | 0.3763 | 0.3178 | 1.2854 | 5 |  |  |
| MRNA | 250.14 | 2027-01-29 | 31 | 250.0 | 24.38 | 23.95 | 0.8346 | 0.6987 | 0.613 | 0.8435 | 1.8646 | 1.3615 | 63 |  |  |

Cheap ratio = option-implied move ÷ the LOWEST of the stock's actual moves over the last 10, 20, 50 and 100 trading days (McMillan). Under 0.75 = unusually cheap. IV pct = where today's option prices sit in the stock's own past year (tastytrade; 0 = cheapest); alerts need it at 25 or below. Not advice; when you buy an option, the most you can lose is what you paid.

Alerts also need the ratio to stay under 0.75 with the stock's single biggest move day removed, so one news jump can't make an option look cheap.

Expiration = the one closest to 30 days out (20 to 45). If that one fails a check, the closest monthly expiration in the same window is tried. Earnings unk = Y means no source gave the next earnings date: check it before buying.

Track record: 17 alerts logged, none expired yet. Full log: cheap_options_alerts.csv

Option prices, stock price, open interest and earnings dates: tastytrade. Price history, the 3-month Treasury rate and backup earnings dates: FMP. Yahoo only as a backup.
