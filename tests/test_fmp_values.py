"""FMP replaces Yahoo as the packet's price, market cap, P/E and revenue source (Dec 12 2026). Sample data is FMP's
real answers from Dec 12 2026 (tests/fmp_sample.json); expected values were checked against Webull and SEC filings."""
import ast
import json
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
tree = ast.parse((ROOT / "generate_packet.py").read_text())
want = {"round2", "yf_last_4_quarters", "yahoo_quarterly_pe", "fmp_values"}
nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in want]
ns = {"pd": pd}
exec(compile(ast.Module(nodes, []), "generate_packet_parts", "exec"), ns)
fmp_values = ns["fmp_values"]
S = json.loads((ROOT / "tests" / "fmp_sample.json").read_text())
EOD = S["JBL"]["eod"]  # 3 real JBL days, newest first; reused for the other two where only the history shape matters


def run(t):
    return fmp_values(S[t]["quote"], S[t]["profile"], S[t]["income"], EOD)


def test_jbl_price_market_cap_pe_revenue():
    v = run("JBL")
    assert v["quote_price"] == 233.01 and v["market_cap"] == 23994081255  # same as Webull, Dec 11 close
    assert v["eps_4q"] == 9.78 and v["pe"] == 23.83  # 3.76 + 2.59 + 2.08 + 1.35; 233.01 / 9.78
    assert v["revenue_4q"] == [10616000000, 8751000000, 8282000000, 8305000000]
    assert v["name"] == "Jabil Inc." and v["currency"] == "USD" and v["revenue_gap"] is None


def test_price_history_oldest_first_with_adjusted_columns():
    p = run("JBL")["prices"]
    assert list(p["date"].dt.strftime("%Y-%m-%d")) == ["2026-12-09", "2026-12-10", "2026-12-11"]
    assert p.iloc[-1][["open", "high", "low", "close", "volume"]].tolist() == [231.99, 234.79, 228.25, 233.01, 1746498]
    assert run("JBL")["last_close"] == 233.01


def test_veco_pe_from_quarters_not_fmp_ready_made():
    # FMP's unrounded -0.0054 and 0.0181 are rounded to cents (-0.01 is what VECO filed with the SEC for Mar 2026):
    # 0.21 + 0.18 - 0.01 + 0.02 = 0.40; 38.48 / 0.40 = 96.2 (Webull 97.07; FMP's own 12-month P/E was 90.95)
    v = run("VECO")
    assert v["eps_4q"] == 0.4 and v["pe"] == 96.2


def test_shoe_loss_gives_no_pe():
    v = run("SHOE")  # -0.46 + 0.23 - 0.21 + 0.33 = -0.11: a loss, so no P/E (SEC side marks it "negative")
    assert v["pe"] is None and v["eps_4q"] is None and v["quote_price"] == 10.16


def test_missing_price_raises_so_yahoo_backup_runs():
    with pytest.raises(ValueError):
        fmp_values({"price": None}, {}, S["JBL"]["income"], EOD)
    with pytest.raises(ValueError):
        fmp_values(S["JBL"]["quote"], {}, [], EOD)


def test_skipped_quarter_is_reported():
    inc = [dict(q) for q in S["JBL"]["income"]]
    inc[1]["date"] = "2025-05-31"  # makes the 4 quarters span more than 300 days
    v = fmp_values(S["JBL"]["quote"], {}, inc, EOD)
    assert v["revenue_4q"] is None and v["revenue_gap"].startswith("skips a quarter")
