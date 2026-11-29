"""One-off test for the LEU EPS fix (delete before merge). For every saved packet, works out SEC's 12-month diluted EPS
the old way (adding 4 quarters) and the new way (filed totals), and compares each P/E with Yahoo's P/E saved in that
packet. Writes probe_results/EPS_TOTALS.md. Changes nothing else."""
import ast
import json
import os
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent
tree = ast.parse((ROOT / "generate_packet.py").read_text())
want = {"round2", "pct_diff", "days", "fresh_start_cutoff", "last_4_quarters", "ttm_from_filing", "eps_ttm_from_totals",
        "split_in_eps"}
ns = {"pd": pd}
exec(compile(ast.Module([n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in want], []), "gp", "exec"), ns)

H = {"User-Agent": f"qanicuq {os.environ.get('SEC_IDENTITY_EMAIL', 'user@example.com')}"}
ciks = {v["ticker"].upper(): int(v["cik_str"]) for v in
        requests.get("https://www.sec.gov/files/company_tickers.json", headers=H, timeout=30).json().values()}


def get(url):
    time.sleep(0.25)
    r = requests.get(url, headers=H, timeout=30)
    r.raise_for_status()
    return r.json()


def yahoo(packet):
    cc = packet.get("cross_check") or {}
    pe = price = None
    for e in cc.get("matches", []) + cc.get("mismatches", []):
        if e.get("field") == "pe" and isinstance(e.get("yfinance"), (int, float)):
            pe = e["yfinance"]
        if e.get("field") == "check_price":
            price = e.get("value")
        if e.get("field") == "last_price" and price is None:
            price = e.get("value")
    return pe, price


rows_out = []
for p in sorted((ROOT / "packets").glob("*.json")):
    t = p.stem
    packet = json.loads(p.read_text())
    yf_pe, price = yahoo(packet)
    line = {"ticker": t, "yahoo_pe": yf_pe, "price": price}
    try:
        if packet.get("foreign_filer"):
            line["result"] = "foreign filer: no P/E check (not affected)"
            rows_out.append(line)
            continue
        cik = ciks[t]
        gaap = get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")["facts"].get("us-gaap", {})
        er = lambda tag: gaap.get(tag, {}).get("units", {}).get("USD/shares", [])
        tag = max(("EarningsPerShareDiluted", "IncomeLossFromContinuingOperationsPerDilutedShare"),
                  key=lambda tg: max((e["end"] for e in er(tg)), default=""))
        rows = er(tag)
        sub = get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")["filings"]["recent"]
        newest_end = next((d for f, d in zip(sub["form"], sub["reportDate"]) if f in ("10-Q", "10-K") and d), "")
        feed_end = max((e["end"] for e in rows if "start" in e), default="")
        q = ns["last_4_quarters"](rows)
        old = sum(q) if q else None
        new = ns["eps_ttm_from_totals"](rows) if q else None
        new = new if new is not None else old
        line.update(feed_end=feed_end, newest_report_end=newest_end, old_eps=old and round(old, 4),
                    new_eps=new and round(new, 4))
        if feed_end < newest_end:
            line["result"] = "SEC feed behind the newest filing: the filing's own figures are used (not affected)"
        elif ns["split_in_eps"](rows):
            line["result"] = "stock split: P/E check skipped (not affected)"
        elif old is None:
            line["result"] = "no 4 quarters (not affected)"
        elif old <= 0 or new <= 0:
            line["result"] = f"EPS not positive (old {old:.4f}, new {new:.4f})"
        else:
            ope, npe = ns["round2"](price / old), ns["round2"](price / new)
            line.update(old_pe=ope, new_pe=npe,
                        old_gap=yf_pe and ns["round2"](ns["pct_diff"](yf_pe, ope)),
                        new_gap=yf_pe and ns["round2"](ns["pct_diff"](yf_pe, npe)))
            line["result"] = "same" if abs(old - new) < 0.005 else "CHANGED"
    except Exception as e:
        line["result"] = f"ERROR {type(e).__name__}: {str(e)[:100]}"
    rows_out.append(line)

changed = [r for r in rows_out if r["result"] == "CHANGED"]
out = ["# EPS totals probe", "", f"tickers: {len(rows_out)}, changed: {len(changed)}", "",
       "## Changed", "```json", json.dumps(changed, indent=1), "```", "", "## All", "```json",
       json.dumps(rows_out, indent=1), "```"]
Path("probe_results").mkdir(exist_ok=True)
Path("probe_results/EPS_TOTALS.md").write_text("\n".join(out) + "\n")
print("\n".join(out[:4]))
