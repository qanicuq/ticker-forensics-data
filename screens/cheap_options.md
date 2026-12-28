# Cheap Options Scan
Run: 2026-12-28 14:39 EST

| Ticker | Spot | Exp | Days | Strike | Call | Put | IV | HV10 | HV20 | HV50 | HV100 | Ratio | IV pct | Your list | Earnings unk |
|--------|------|-----|------|--------|------|-----|----|------|------|------|-------|-------|--------|-----------|--------------|
| NVDA | 141.12 | 2027-01-29 | 32 | 140.0 | 8.88 | 7.2 | 0.4838 | 0.7386 | 0.6931 | 0.9224 | 0.6964 | 0.6981 | 74 |  |  |
| PFE | 26.77 | 2027-01-29 | 32 | 27.0 | 0.49 | 0.96 | 0.2274 | 0.3724 | 0.2831 | 0.2578 | 0.2309 | 0.9849 | 13 |  |  |
| GOOGL | 290.84 | 2027-01-29 | 32 | 290.0 | 12.03 | 10.15 | 0.3231 | 0.3112 | 0.4042 | 0.4753 | 0.3695 | 1.0383 | 18 |  |  |
| GOOG | 286.63 | 2027-01-29 | 32 | 285.0 | 12.12 | 9.35 | 0.3171 | 0.3052 | 0.3971 | 0.4577 | 0.3548 | 1.0389 | 18 |  |  |
| SNDK | 87.34 | 2027-01-29 | 32 | 85.0 | 10.1 | 7.35 | 0.8547 | 0.8041 | 0.9452 | 1.2408 | 1.0313 | 1.063 | 16 |  |  |
| PLTR | 207.59 | 2027-01-29 | 32 | 205.0 | 12.38 | 9.05 | 0.4372 | 0.4054 | 0.4613 | 0.6065 | 0.5362 | 1.0786 | 2 |  |  |
| COIN | 98.01 | 2027-01-29 | 32 | 100.0 | 7.18 | 8.85 | 0.6855 | 0.6222 | 0.8191 | 0.7432 | 0.7564 | 1.1017 | 40 |  |  |
| AMZN | 274.22 | 2027-01-29 | 32 | 275.0 | 9.5 | 9.3 | 0.2904 | 0.2123 | 0.2401 | 0.379 | 0.3177 | 1.3682 | 5 |  |  |

Cheap ratio = option-implied move ÷ the LOWEST of the stock's actual moves over the last 10, 20, 50 and 100 trading days (McMillan). Under 0.75 = unusually cheap. IV pct = where today's option prices sit in the stock's own past year (tastytrade; 0 = cheapest); alerts need it at 25 or below. Not advice; when you buy an option, the most you can lose is what you paid.

Alerts also need the ratio to stay under 0.75 with the stock's single biggest move day removed, so one news jump can't make an option look cheap.

Expiration = the one closest to 30 days out (20 to 45). If that one fails a check, the closest monthly expiration in the same window is tried. Earnings unk = Y means no source gave the next earnings date: check it before buying.

Track record: 17 alerts logged, none expired yet. Full log: cheap_options_alerts.csv

Option prices, stock price, open interest and earnings dates: tastytrade. Price history, the 3-month Treasury rate and backup earnings dates: FMP. Yahoo only as a backup.
