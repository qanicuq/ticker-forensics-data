"""SEC's 12-month diluted EPS comes from the company's filed totals, not from adding per-share quarters
(LEU Nov 29 2026: quarters gave $3.15, P/E 27.12, a false 6.53% gap vs Yahoo's 25.35; the filed totals give $3.37)."""
import ast
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / "generate_packet.py").read_text()
tree = ast.parse(SRC)
want = {"round2", "pct_diff", "days", "fresh_start_cutoff", "last_4_quarters", "ttm_from_filing", "eps_ttm_from_totals"}
nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in want]
ns = {"pd": pd}
exec(compile(ast.Module(nodes, []), "generate_packet_parts", "exec"), ns)

# LEU (Centrus) diluted EPS: SEC filings through the Q3 2026 10-Q (filed 2026-11-05); Q3 2026 figures match its
# Nov 4 2026 release (diluted 1.41 for the quarter, 2.63 for 9 months; 3.16 for the 2025 9 months)
LEU = [
    {"start": "2025-01-01", "end": "2025-03-31", "val": 1.60, "filed": "2025-05-08", "form": "10-Q"},
    {"start": "2025-04-01", "end": "2025-06-30", "val": 1.59, "filed": "2025-08-06", "form": "10-Q"},
    {"start": "2025-01-01", "end": "2025-06-30", "val": 3.22, "filed": "2025-08-06", "form": "10-Q"},
    {"start": "2025-07-01", "end": "2025-09-30", "val": 0.19, "filed": "2025-11-06", "form": "10-Q"},
    {"start": "2025-01-01", "end": "2025-09-30", "val": 3.16, "filed": "2025-11-06", "form": "10-Q"},
    {"start": "2025-01-01", "end": "2025-12-31", "val": 3.90, "filed": "2026-02-11", "form": "10-K"},
    {"start": "2026-01-01", "end": "2026-03-31", "val": 0.45, "filed": "2026-05-06", "form": "10-Q"},
    {"start": "2026-04-01", "end": "2026-06-30", "val": 0.77, "filed": "2026-08-06", "form": "10-Q"},
    {"start": "2026-01-01", "end": "2026-06-30", "val": 1.21, "filed": "2026-08-06", "form": "10-Q"},
    {"start": "2025-07-01", "end": "2025-09-30", "val": 0.19, "filed": "2026-11-05", "form": "10-Q"},
    {"start": "2025-01-01", "end": "2025-09-30", "val": 3.16, "filed": "2026-11-05", "form": "10-Q"},
    {"start": "2026-07-01", "end": "2026-09-30", "val": 1.41, "filed": "2026-11-05", "form": "10-Q"},
    {"start": "2026-01-01", "end": "2026-09-30", "val": 2.63, "filed": "2026-11-05", "form": "10-Q"},
]
PRICE = 85.43


def test_leu_old_quarter_sum_was_315():
    q = ns["last_4_quarters"](LEU)
    assert [round(v, 2) for v in q] == [0.52, 0.45, 0.77, 1.41]  # Q4 2025 = 3.90 - 1.60 - 1.59 - 0.19
    assert ns["round2"](PRICE / sum(q)) == 27.12


def test_leu_filed_totals_give_337_and_match_yahoo():
    v = ns["eps_ttm_from_totals"](LEU)
    assert round(v, 4) == 3.37  # 3.90 + 2.63 - 3.16
    pe = ns["round2"](PRICE / v)
    assert pe == 25.35
    assert ns["pct_diff"](25.35, pe) <= 5


def test_feed_ending_on_a_10k_uses_the_full_year():
    rows = [e for e in LEU if e["end"] <= "2025-12-31"]
    assert ns["eps_ttm_from_totals"](rows) == 3.90


def test_quarters_only_no_totals_gives_none():
    rows = [e for e in LEU if 80 <= (pd.Timestamp(e["end"]) - pd.Timestamp(e["start"])).days <= 100]
    assert ns["eps_ttm_from_totals"](rows) is None  # code then keeps the 4-quarter sum


def test_no_full_prior_year_gives_none():
    rows = [e for e in LEU if e["end"] != "2025-12-31"]  # e.g. a fresh-start year with no 12-month figure
    assert ns["eps_ttm_from_totals"](rows) is None
