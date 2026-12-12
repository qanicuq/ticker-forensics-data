"""P/E cross-check allows up to 5% (Yahoo and SEC EPS come from different sources; JBL Nov 28 2026)."""
import ast
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / "generate_packet.py").read_text()
tree = ast.parse(SRC)
want = {"round2", "pct_diff", "compare_field"}
nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in want]
ns = {"pd": pd, "FEED": "yfinance"}  # FEED: where the checked figures came from (fmp or yfinance)
exec(compile(ast.Module(nodes, []), "generate_packet_parts", "exec"), ns)


def run(field, yf_val, sec_val, threshold):
    ns["packet"] = {"cross_check": {"matches": [], "mismatches": []}, "errors": []}
    ns["compare_field"](field, yf_val, sec_val, threshold)
    return ns["packet"]["cross_check"]


def test_jbl_pe_gap_is_a_match_at_5():
    cc = run("pe", 23.4, 24.2, 5)
    assert len(cc["matches"]) == 1 and cc["mismatches"] == []


def test_pe_gap_over_5_is_still_a_mismatch():
    cc = run("pe", 22.0, 24.2, 5)
    assert len(cc["mismatches"]) == 1


def test_both_pe_limits_are_5():
    assert 'compare_field("pe", yf_pe, sec_pe, 5)' in SRC
    assert 'd <= (5 if field == "pe" else 2)' in SRC
