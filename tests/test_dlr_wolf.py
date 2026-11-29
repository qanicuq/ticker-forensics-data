"""DLR and WOLF false alarms (Nov 29 2026): stale SEC share count, Yahoo quarter gap, fresh-start (post-bankruptcy) year."""
import ast
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
tree = ast.parse((ROOT / "generate_packet.py").read_text())
want = {"round2", "days", "fresh_start_cutoff", "last_4_quarters", "use_newer_cover", "yf_last_4_quarters"}
nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in want]
ns = {"pd": pd}
exec(compile(ast.Module(nodes, []), "generate_packet_parts", "exec"), ns)
last_4_quarters = ns["last_4_quarters"]
use_newer_cover = ns["use_newer_cover"]
yf_last_4_quarters = ns["yf_last_4_quarters"]


def row(start, end, val, form, filed):
    return {"start": start, "end": end, "val": val, "form": form, "filed": filed}


# WOLF revenue as SEC's feed has it, plus the Q1 fiscal 2027 quarter from the Nov 5 2026 10-Q ($155.0M)
WOLF_REV = [
    row("2024-07-01", "2025-06-29", 757.6e6, "10-K", "2025-08-26"),
    row("2025-06-30", "2025-09-28", 196.8e6, "10-Q", "2025-11-07"),
    row("2025-06-30", "2025-09-29", 196.8e6, "10-K", "2026-08-20"),  # old company's last months
    row("2025-09-30", "2025-12-28", 168.5e6, "10-Q", "2026-02-06"),
    row("2025-09-30", "2026-03-29", 318.7e6, "10-Q", "2026-05-07"),
    row("2025-12-29", "2026-03-29", 150.2e6, "10-Q", "2026-05-07"),
    row("2025-09-30", "2026-06-28", 468.3e6, "10-K", "2026-08-20"),  # new company, 9 months
    row("2026-06-29", "2026-09-27", 155.0e6, "10-Q", "2026-11-05"),
]

WOLF_EPS = [
    row("2024-07-01", "2025-06-29", -11.39, "10-K", "2025-08-26"),
    row("2025-06-30", "2025-09-28", -4.12, "10-Q", "2025-11-07"),
    row("2025-06-30", "2025-09-29", 2.22, "10-K", "2026-08-20"),  # includes the one-time bankruptcy gain, old shares
    row("2025-09-30", "2025-12-28", -5.78, "10-Q", "2026-02-06"),
    row("2025-09-30", "2026-03-29", -8.27, "10-Q", "2026-05-07"),
    row("2025-12-29", "2026-03-29", -3.05, "10-Q", "2026-05-07"),
    row("2025-09-30", "2026-06-28", -10.64, "10-K", "2026-08-20"),
    row("2026-06-29", "2026-09-27", -2.61, "10-Q", "2026-11-05"),
]


def test_wolf_revenue_uses_new_company_quarters_only():
    q = last_4_quarters(WOLF_REV, dated=True)
    assert [d for d, _ in q] == ["2025-12-28", "2026-03-29", "2026-06-28", "2026-09-27"]
    assert round(sum(v for _, v in q) / 1e6, 1) == 623.3  # Yahoo's 623.3M


def test_wolf_q4_worked_out_from_nine_month_total():
    q = dict(last_4_quarters(WOLF_REV, dated=True))
    assert round(q["2026-06-28"] / 1e6, 1) == 149.6  # 468.3 - 168.5 - 150.2


def test_wolf_eps_never_mixes_old_company_gain():
    q = last_4_quarters(WOLF_EPS)
    assert q is not None and len(q) == 4
    assert 2.22 not in q and -4.12 not in q
    assert sum(q) < 0  # a loss: the P/E check reports "not meaningful" instead of an error


def test_wolf_without_newest_quarter_is_not_filled_with_old_company():
    q = last_4_quarters(WOLF_REV[:-1])  # feed missing the Nov 5 10-Q
    assert q is None  # only 3 new-company quarters: no sum rather than a mixed one


def test_normal_company_unchanged():
    rows = [
        row("2025-01-01", "2025-03-31", 10.0, "10-Q", "2025-05-01"),
        row("2025-04-01", "2025-06-30", 11.0, "10-Q", "2025-08-01"),
        row("2025-07-01", "2025-09-30", 12.0, "10-Q", "2025-11-01"),
        row("2025-01-01", "2025-12-31", 46.0, "10-K", "2026-02-15"),
        row("2026-01-01", "2026-03-31", 14.0, "10-Q", "2026-05-01"),
        row("2026-01-01", "2026-06-30", 29.0, "10-Q", "2026-08-01"),  # 6-month to-date figure, ignored
        row("2026-04-01", "2026-06-30", 15.0, "10-Q", "2026-08-01"),
    ]
    assert last_4_quarters(rows) == [12.0, 13.0, 14.0, 15.0]


def test_dlr_newer_cover_count_used():
    assert use_newer_cover("2026-04-29", 378325814.0, "2026-10-27")
    assert round(378325814 * 167.16 / 1e9, 2) == 63.24  # vs Yahoo $64.36B: 1.76% apart, under the 5% limit


def test_cover_not_used_when_older_or_missing():
    assert not use_newer_cover("2026-10-27", 351406070.0, "2026-04-29")
    assert not use_newer_cover("2026-04-29", None, "2026-10-27")
    assert not use_newer_cover("2026-04-29", 0, "2026-10-27")
    assert not use_newer_cover("2026-04-29", 378325814.0, None)


def test_dlr_yahoo_quarter_gap_detected():
    # Yahoo's table without the Jun 30 2026 quarter (in thousands)
    s = pd.Series({pd.Timestamp("2026-09-30"): 1902418.0, pd.Timestamp("2026-06-30"): float("nan"),
                   pd.Timestamp("2026-03-31"): 1635173.0, pd.Timestamp("2025-12-31"): 1634671.0,
                   pd.Timestamp("2025-09-30"): 1577234.0})
    vals, gap = yf_last_4_quarters(s)
    assert vals is None and "skips a quarter" in gap


def test_yahoo_quarter_missing_column_also_detected():
    s = pd.Series({pd.Timestamp("2026-09-30"): 1.0, pd.Timestamp("2026-03-31"): 1.0,
                   pd.Timestamp("2025-12-31"): 1.0, pd.Timestamp("2025-09-30"): 1.0})
    assert yf_last_4_quarters(s)[0] is None


def test_yahoo_full_quarters_unchanged():
    s = pd.Series({pd.Timestamp("2026-09-30"): 1902418.0, pd.Timestamp("2026-06-30"): 1924040.0,
                   pd.Timestamp("2026-03-31"): 1635173.0, pd.Timestamp("2025-12-31"): 1634671.0,
                   pd.Timestamp("2025-09-30"): 1577234.0})
    vals, gap = yf_last_4_quarters(s)
    assert gap is None and sum(vals) == 7096302.0  # DLR's real 12 months


def test_yahoo_fewer_than_four_returned_as_is():
    s = pd.Series({pd.Timestamp("2026-09-30"): 5.0, pd.Timestamp("2026-06-30"): 6.0})
    assert yf_last_4_quarters(s) == ([5.0, 6.0], None)
