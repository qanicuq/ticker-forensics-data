"""One-off probe (delete before merge): what Yahoo gives for SHOE (and JBL as a control) today."""
import yfinance as yf

out = ["# Yahoo EPS probe", ""]
for t in ("SHOE", "JBL"):
    tk = yf.Ticker(t)
    info = tk.info or {}
    out.append(f"## {t}")
    for k in ("currentPrice", "regularMarketPrice", "trailingEps", "trailingPE", "marketCap"):
        out.append(f"- info {k}: {info.get(k)}")
    q = tk.quarterly_income_stmt
    if q is not None and not q.empty:
        r = next((x for x in q.index if str(x).lower() == "diluted eps"), None)
        out.append("- quarterly Diluted EPS: " + (", ".join(f"{d.date()}={v}" for d, v in q.loc[r].items()) if r is not None else "row missing"))
    else:
        out.append("- quarterly income statement: empty")
    out.append("")
open("probe_results/YAHOO_EPS.md", "w").write("\n".join(out))
print("\n".join(out))
