"""P/E check also accepts SEC's BASIC EPS, because Yahoo's trailingEps can be basic (VECO Nov 28 2026:
Yahoo P/E 88.84 = $38.20 / $0.43 basic, SEC diluted P/E 95.5 = $38.20 / $0.40, a false 6.97% gap)."""
import ast
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / "generate_packet.py").read_text()
tree = ast.parse(SRC)
want = {"round2", "pct_diff", "days", "last_4_quarters", "ttm_from_filing", "basic_eps_ttm", "pe_basic_match"}
nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in want]
ns = {"pd": pd}
exec(compile(ast.Module(nodes, []), "generate_packet_parts", "exec"), ns)

# VECO's SEC basic EPS feed as of Nov 28 2026: it stops at Jun 30 2026 (the Q3 10-Q is newer)
VECO_FEED = [
    {"start": "2025-01-01", "end": "2025-03-31", "val": 0.21, "filed": "2025-05-07"},
    {"start": "2025-04-01", "end": "2025-06-30", "val": 0.20, "filed": "2025-08-06"},
    {"start": "2025-01-01", "end": "2025-06-30", "val": 0.41, "filed": "2025-08-06"},
    {"start": "2025-07-01", "end": "2025-09-30", "val": 0.18, "filed": "2025-11-05"},
    {"start": "2025-01-01", "end": "2025-09-30", "val": 0.58, "filed": "2025-11-05"},
    {"start": "2025-01-01", "end": "2025-12-31", "val": 0.60, "filed": "2026-02-25"},
    {"start": "2026-01-01", "end": "2026-03-31", "val": -0.01, "filed": "2026-05-05"},
    {"start": "2026-04-01", "end": "2026-06-30", "val": 0.19, "filed": "2026-08-05"},
    {"start": "2026-01-01", "end": "2026-06-30", "val": 0.19, "filed": "2026-08-05"},
]
VECO_10Q = {"form": "10-Q", "accn": "0001104659-26-122721", "end": "2026-09-30"}
# basic EPS in VECO's Q3 2026 10-Q (same as its Nov 4 2026 release)
VECO_10Q_FIGS = {("2026-07-01", "2026-09-30"): 0.22, ("2025-07-01", "2025-09-30"): 0.18,
                 ("2026-01-01", "2026-09-30"): 0.41, ("2025-01-01", "2025-09-30"): 0.58}


def cc_with(yf, sec):
    return {"matches": [], "mismatches": [{"field": "pe", "yfinance": yf, "sec": sec, "pct_diff": ns["round2"](ns["pct_diff"](yf, sec))}]}


def test_veco_basic_from_filing_is_043():
    seen = []
    b = ns["basic_eps_ttm"](VECO_FEED, VECO_10Q, lambda accn: seen.append(accn) or VECO_10Q_FIGS)
    assert seen == [VECO_10Q["accn"]]
    assert round(b, 4) == 0.43
    assert ns["round2"](38.2 / b) == 88.84


def test_feed_used_when_not_behind():
    nr = {"form": "10-Q", "accn": "x", "end": "2026-06-30"}
    b = ns["basic_eps_ttm"](VECO_FEED, nr, lambda accn: (_ for _ in ()).throw(AssertionError("no filing read")))
    assert round(b, 4) == round(0.18 + (0.60 - 0.21 - 0.20 - 0.18) - 0.01 + 0.19, 4)


def test_veco_pe_moves_to_matches():
    cc = cc_with(88.84, 95.5)
    ns["pe_basic_match"](cc, 88.84)
    assert cc["mismatches"] == []
    m = cc["matches"][0]
    assert m["sec"] == 95.5 and m["sec_basic"] == 88.84 and m["pct_diff_basic"] == 0.0 and "basic" in m["basis"]


def test_real_gap_stays_a_mismatch():
    cc = cc_with(70.0, 95.5)
    ns["pe_basic_match"](cc, 88.84)
    assert len(cc["mismatches"]) == 1 and cc["matches"] == []


def test_no_basic_figure_changes_nothing():
    cc = cc_with(88.84, 95.5)
    ns["pe_basic_match"](cc, None)
    assert len(cc["mismatches"]) == 1


def test_wired_in():
    assert 'pe_basic_match(packet["cross_check"], sec_pe_basic)' in SRC
    assert "sec_pe_basic = None" in SRC
