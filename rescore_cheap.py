"""One-off (2026-12-12): re-score the Fri Dec 11 2:40 PM Cheap Options Scan under the 2026-12-12a rules.

Uses Friday's saved option prices and IV (screens/cheap_options.md). Price history = Yahoo closes through
Thu Dec 10 plus Friday's scan-time spot, which is how the live scan builds it. IV percentile = tastytrade now
(its value as of Friday's close). Writes screens/cheap_options_rescore.md and prints a check of HV20 against
the HV20 Friday's run saved.
"""
import math
import pandas as pd
import yfinance as yf
from cheap_options import (HV_DAYS, CHEAP, IV_PCT_MAX, hv, iv_percentile, is_cheap, get_metrics, tt_symbol,
                           get_watchlist, get_diamond)

rows = []
for line in open("screens/cheap_options.md"):
    p = [c.strip() for c in line.strip().strip("|").split("|")]
    if len(p) == 12 and p[0] not in ("Ticker",) and not p[0].startswith("-"):
        rows.append(dict(ticker=p[0], spot=float(p[1]), expiration=p[2], days=int(p[3]), strike=float(p[4]),
                         call_mid=float(p[5]), put_mid=float(p[6]), iv=float(p[7]), hv20_fri=float(p[8]),
                         earnings_unknown=p[11] == "Y"))
assert len(rows) == 23, len(rows)

your_list = set(get_watchlist()) | set(get_diamond())
metrics = get_metrics([tt_symbol(r["ticker"]) for r in rows])
out, worst = [], 0.0
for r in rows:
    hist = yf.Ticker(r["ticker"]).history(start="2026-05-01", end="2026-12-11")  # end is exclusive: through Dec 10
    closes = hist["Close"].dropna()
    closes = pd.concat([closes, pd.Series([r["spot"]], index=[pd.Timestamp("2026-12-11", tz=closes.index.tz)])])
    last21 = closes.iloc[-21:]
    log_rets = (last21 / last21.shift(1)).apply(math.log).dropna()
    hv20_ex = float(log_rets.drop(log_rets.abs().idxmax()).std(ddof=1) * math.sqrt(252))
    hvs = {n: hv(closes, n) for n in HV_DAYS}
    hv_low = min(hvs.values())
    worst = max(worst, abs(hvs[20] - r["hv20_fri"]))
    print(f"{r['ticker']}: HV20 now {hvs[20]:.4f} vs Friday {r['hv20_fri']:.4f}")
    out.append(dict(r, hv10=round(hvs[10], 4), hv20=round(hvs[20], 4), hv50=round(hvs[50], 4),
                    hv100=round(hvs[100], 4), hv_low=round(hv_low, 4), ratio=round(r["iv"] / hv_low, 4),
                    ratio_ex=round(r["iv"] / hv20_ex, 4), iv_pct=iv_percentile(metrics.get(tt_symbol(r["ticker"]))),
                    your_list=r["ticker"] in your_list))
print(f"Largest HV20 difference vs Friday: {worst:.4f}")

out.sort(key=lambda x: x["ratio"])
hits = [r for r in out if is_cheap(r)]
print("Pass new rules:", [r["ticker"] for r in hits] or "none")
for r in out:
    print(r["ticker"], "ratio", r["ratio"], "ratio_ex", r["ratio_ex"], "iv_pct", r["iv_pct"])

md = ["# Cheap Options Scan",
      "Run: 2026-12-12 (Saturday re-score, started by hand) of the Fri 2026-12-11 14:40 EST scan under the "
      "2026-12-12a rules (SKILL.md 2026-12-12a, McMillan). Option prices and IV are Friday 2:40 PM's; "
      "IV pct is tastytrade's as of Friday's close. Market closed, so no new prices were taken.",
      "",
      "| Ticker | Spot | Exp | Days | Strike | Call | Put | IV | HV10 | HV20 | HV50 | HV100 | Ratio | IV pct | Your list | Earnings unk |",
      "|--------|------|-----|------|--------|------|-----|----|------|------|------|-------|-------|--------|-----------|--------------|"]
for r in out:
    md.append(f"| {r['ticker']} | {r['spot']} | {r['expiration']} | {r['days']} | {r['strike']} | "
              f"{r['call_mid']} | {r['put_mid']} | {r['iv']} | {r['hv10']} | {r['hv20']} | {r['hv50']} | {r['hv100']} | "
              f"{r['ratio']} | {'' if r['iv_pct'] is None else round(r['iv_pct'] * 100)} | "
              f"{'Y' if r['your_list'] else ''} | {'Y' if r['earnings_unknown'] else ''} |")
md.append("")
md.append("Passing all the alert rules: " + (", ".join(r["ticker"] for r in hits) if hits else "none") + ".")
open("screens/cheap_options_rescore.md", "w").write("\n".join(md) + "\n")
