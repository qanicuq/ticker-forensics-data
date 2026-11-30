"""Backup Yahoo P/E from Yahoo's last 4 quarterly diluted EPS, used only when Yahoo's quote data has neither
trailingEps nor trailingPE (SHOE, Nov 25 and Nov 30 2026)."""
import ast
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
tree = ast.parse((ROOT / "generate_packet.py").read_text())
want = {"round2", "yf_last_4_quarters", "yahoo_pe", "yahoo_quarterly_pe"}
nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in want]
ns = {"pd": pd}
exec(compile(ast.Module(nodes, []), "generate_packet_parts", "exec"), ns)
yahoo_pe = ns["yahoo_pe"]
yahoo_quarterly_pe = ns["yahoo_quarterly_pe"]


def row(values, dates):
    return pd.Series(values, index=[pd.Timestamp(d) for d in dates])


Q4 = ["2026-11-01", "2026-08-02", "2026-05-03", "2026-02-01"]  # 4 straight quarters, newest first


def test_shoe_case_quote_data_empty_so_backup_is_needed():
    # SHOE Nov 30 2026: Yahoo's quote data had no trailingEps and no trailingPE
    assert yahoo_pe({"currentPrice": 11.34}) is None


def test_four_quarters_give_price_over_their_sum():
    # made-up quarters adding to $0.88 (Webull's SHOE 12-month EPS was $0.8824); 11.34 / 0.88 = 12.886... -> 12.89
    pe, eps = yahoo_quarterly_pe(11.34, row([0.20, 0.25, 0.18, 0.25], Q4))
    assert eps == 0.88
    assert pe == 12.89


def test_newest_four_used_when_more_quarters_exist():
    r = row([0.20, 0.25, 0.18, 0.25, 9.99], Q4 + ["2025-11-02"])
    assert yahoo_quarterly_pe(11.34, r) == (12.89, 0.88)


def test_blank_quarter_in_the_middle_gives_none():
    # Yahoo left one quarter blank, so the newest 4 left span more than 300 days: no P/E rather than a wrong one
    r = row([0.20, float("nan"), 0.18, 0.25, 0.30], Q4 + ["2025-11-02"])
    assert yahoo_quarterly_pe(11.34, r) == (None, None)


def test_fewer_than_four_quarters_gives_none():
    assert yahoo_quarterly_pe(11.34, row([0.20, 0.25, 0.18], Q4[:3])) == (None, None)


def test_loss_or_zero_total_gives_none():
    assert yahoo_quarterly_pe(11.34, row([-0.50, 0.25, 0.18, 0.05], Q4)) == (None, None)
    assert yahoo_quarterly_pe(11.34, row([-0.25, 0.25, 0.0, 0.0], Q4)) == (None, None)


def test_missing_or_bad_price_gives_none():
    r = row([0.20, 0.25, 0.18, 0.25], Q4)
    assert yahoo_quarterly_pe(None, r) == (None, None)
    assert yahoo_quarterly_pe("abc", r) == (None, None)
    assert yahoo_quarterly_pe(0, r) == (None, None)


def test_no_eps_row_gives_none():
    assert yahoo_quarterly_pe(11.34, None) == (None, None)


def test_backup_only_runs_when_quote_pe_missing():
    # the main build calls the backup only under "if yf_pe is None"
    src = (ROOT / "generate_packet.py").read_text()
    i = src.index("yahoo_quarterly_pe(quote_price")
    assert "if yf_pe is None:" in src[i - 200:i]
