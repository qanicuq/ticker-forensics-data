"""Yahoo P/E uses Yahoo's current price / trailingEps, not the lagging trailingPE (JBL, Nov 28 2026)."""
import ast
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
tree = ast.parse((ROOT / "generate_packet.py").read_text())
want = {"round2", "yahoo_pe"}
nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in want]
ns = {"pd": pd}
exec(compile(ast.Module(nodes, []), "generate_packet_parts", "exec"), ns)
yahoo_pe = ns["yahoo_pe"]


def test_jbl_lagging_trailing_pe_is_ignored():
    # JBL Nov 28 2026: price $235.91, FY2026 diluted EPS $9.75, Yahoo trailingPE 23.4 from the Nov 25 close
    assert yahoo_pe({"currentPrice": 235.91, "trailingEps": 9.75, "trailingPE": 23.4}) == 24.2


def test_regular_market_price_used_when_current_price_missing():
    assert yahoo_pe({"regularMarketPrice": 235.91, "trailingEps": 9.75}) == 24.2


def test_falls_back_to_trailing_pe_when_eps_missing():
    assert yahoo_pe({"currentPrice": 235.91, "trailingPE": 23.4}) == 23.4


def test_falls_back_when_eps_not_a_number():
    assert yahoo_pe({"currentPrice": 235.91, "trailingEps": "abc", "trailingPE": 23.4}) == 23.4
    assert yahoo_pe({"currentPrice": 235.91, "trailingEps": float("nan"), "trailingPE": 23.4}) == 23.4


def test_negative_eps_gives_no_pe():
    assert yahoo_pe({"currentPrice": 10.0, "trailingEps": -1.5}) is None


def test_nothing_available_gives_none():
    assert yahoo_pe({}) is None
