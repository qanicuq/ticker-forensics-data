"""One-time test: can FMP replace Yahoo? Pulls SHOE, VECO, JBL from FMP and checks them against SEC filings.
Writes tools/fmp_test_results.json. The API key is sent in a header and never written or printed."""
import json, os, sys, urllib.request, urllib.error
from datetime import date

TICKERS = ["SHOE", "VECO", "JBL"]
KEY_NAME = next((n for n in ("FMP_API_KEY", "FMP_KEY", "FMP") if os.environ.get(n)), None)
KEY = os.environ.get(KEY_NAME or "", "")
SEC_UA = {"User-Agent": f"ticker-forensics {os.environ.get('SEC_IDENTITY_EMAIL', '')}"}


def get(url, headers):
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")[:300].replace(KEY, "***") if KEY else ""
    except Exception as e:
        return 0, str(e)[:300]


def fmp(path):
    return get(f"https://financialmodelingprep.com/stable/{path}", {"apikey": KEY})


def sec_quarters(facts, tag_list, unit):
    """SEC values for ~3-month periods, keyed by period end date (latest filing wins)."""
    out = {}
    for tag in tag_list:
        for v in facts.get("facts", {}).get("us-gaap", {}).get(tag, {}).get("units", {}).get(unit, []):
            if "start" not in v:
                continue
            days = (date.fromisoformat(v["end"]) - date.fromisoformat(v["start"])).days
            if 80 <= days <= 100:
                out.setdefault(v["end"], v["val"])
    return out


def main():
    result = {"secret_name_found": KEY_NAME, "tickers": {}}
    if not KEY:
        result["error"] = "No FMP secret found under FMP_API_KEY, FMP_KEY or FMP"
        json.dump(result, open("tools/fmp_test_results.json", "w"), indent=2)
        sys.exit(1)

    _, cik_map = get("https://www.sec.gov/files/company_tickers.json", SEC_UA)
    ciks = {v["ticker"]: str(v["cik_str"]).zfill(10) for v in cik_map.values()} if isinstance(cik_map, dict) else {}

    for t in TICKERS:
        r = {}
        for name, path in [("quote", f"quote?symbol={t}"),
                           ("profile", f"profile?symbol={t}"),
                           ("income_q", f"income-statement?symbol={t}&period=quarter&limit=5"),
                           ("ratios_ttm", f"ratios-ttm?symbol={t}"),
                           ("key_metrics_ttm", f"key-metrics-ttm?symbol={t}")]:
            status, body = fmp(path)
            r[name] = {"http": status, "data": body[0] if name != "income_q" and isinstance(body, list) and body else body}

        # Quarterly EPS / revenue / operating income from FMP vs SEC
        inc = r["income_q"]["data"] if isinstance(r["income_q"]["data"], list) else []
        sec = {}
        if t in ciks:
            s, facts = get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{ciks[t]}.json", SEC_UA)
            if s == 200:
                sec = {
                    "eps_diluted": sec_quarters(facts, ["EarningsPerShareDiluted"], "USD/shares"),
                    "eps_basic": sec_quarters(facts, ["EarningsPerShareBasic"], "USD/shares"),
                    "revenue": sec_quarters(facts, ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues"], "USD"),
                    "op_income": sec_quarters(facts, ["OperatingIncomeLoss"], "USD"),
                }
        rows = []
        for q in inc:
            end = q.get("date")
            row = {"period_end": end, "period": f"{q.get('fiscalYear')} {q.get('period')}"}
            for k_fmp, k_sec in [("epsDiluted", "eps_diluted"), ("eps", "eps_basic"),
                                 ("revenue", "revenue"), ("operatingIncome", "op_income")]:
                sv = sec.get(k_sec, {}).get(end)
                fv = q.get(k_fmp)
                row[k_sec] = {"fmp": fv, "sec": sv,
                              "match": None if sv is None or fv is None else abs(fv - sv) <= max(0.011, abs(sv) * 0.005)}
            rows.append(row)
        r["fmp_vs_sec_quarters"] = rows

        # P/E check: FMP's own P/E vs price / last 4 quarters' diluted EPS
        price = (r["quote"]["data"] or {}).get("price") if isinstance(r["quote"]["data"], dict) else None
        eps4 = [q.get("epsDiluted") for q in inc[:4]]
        if price and len(eps4) == 4 and None not in eps4 and sum(eps4) > 0:
            r["pe_check"] = {"price": price, "ttm_eps_diluted_sum": round(sum(eps4), 4),
                             "pe_worked_out": round(price / sum(eps4), 2),
                             "fmp_quote_pe": r["quote"]["data"].get("pe"),
                             "fmp_ratios_ttm_pe": (r["ratios_ttm"]["data"] or {}).get("priceToEarningsRatioTTM")
                             if isinstance(r["ratios_ttm"]["data"], dict) else None}
        result["tickers"][t] = r

    for name, path in [("eod_adjusted_JBL", "historical-price-eod/dividend-adjusted?symbol=JBL&from=2026-12-01"),
                       ("fx_CNYUSD", "quote?symbol=CNYUSD"), ("fx_EURUSD", "quote?symbol=EURUSD")]:
        status, body = fmp(path)
        result[name] = {"http": status, "data": body[:3] if isinstance(body, list) else body}
    json.dump(result, open("tools/fmp_test_results.json", "w"), indent=2, default=str)
    print("done; secret name used:", KEY_NAME)


if __name__ == "__main__":
    main()
