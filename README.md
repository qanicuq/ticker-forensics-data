# ticker-forensics-data
Data layer for Ticker Forensics: gathers compact JSON packets from open-source libraries

`engine/` holds a copy of the Ticker Forensics page's value engine. The cloud worker runs `node engine/run_engine.js` on saved Webull results to build reports for requests that don't come from the page (e.g. Option Calc). If the page's engine changes, copy it here too.

`diamond_screen.py` (workflow `Diamond Screen`) runs Mon/Wed/Fri after the close and saves a shortlist of cheap, financially sound small caps to `screens/diamond_screen.md`, using the value-investing-library SKILL.md rules (copy in `skill/value-investing-library/SKILL.md`). It finds candidates to research in Ticker Forensics, not buys. `paper_track.py` runs right after it and paper-tests the ranking forward (monthly 20-stock baskets held 12 months, old vs new ranking, vs IWN and SPY) in `screens/paper_track.md`.

## Cheap Options Scan
The Cheap Options Scan looks for stock options whose prices imply less movement than the stock has actually shown over each of the last 10, 20, 50 and 100 trading days (at most 75% of the lowest), and whose prices are also low against the stock's own past year of option prices (tastytrade IV percentile at or below 25; McMillan, since 2026-12-12). It uses the expiration closest to 30 days out, or the closest monthly one if that fails a check. It runs every weekday at 11:31 AM and 2:31 PM New York time and sends a phone notification only when it finds unusually cheap options (each ticker once a day). `screens/iv_history.csv` keeps every scan's rows with the scan time, to compare the two scans. Add your favorite tickers to `screens/cheap_options_watchlist.txt` to include them in the scan.

## Past Calls Report Card
Every Forensic Analysis verdict is saved to `calls/log.csv` by `worker/log_call.py`. Each Saturday, `score_calls.py` (workflow `Past Calls Report Card`) checks how each call did after 30, 90 and 180 days, starting from the first close after the call, compared with SPY, and writes `calls/scorecard.md`. AVOID calls count as right when the stock trails SPY.
