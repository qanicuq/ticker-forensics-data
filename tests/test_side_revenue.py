"""SEC's "Revenues" line can be a small side figure instead of total sales (VTSI Dec 30 2026: false 1378% gap,
$1,337,311 vs $19,773,833). Then the contract-revenue line is used; otherwise "Revenues" still wins (OGE, NFG)."""
import ast
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import diamond_screen

SRC = (ROOT / "generate_packet.py").read_text()
tree = ast.parse(SRC)
want = {"round2", "days", "fresh_start_cutoff", "last_4_quarters", "revenues_is_side_line", "pick_revenue_tag"}
nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in want]
ns = {"pd": pd}
exec(compile(ast.Module(nodes, []), "generate_packet_parts", "exec"), ns)

TOTAL = "Revenues"
CONTRACT = "RevenueFromContractWithCustomerExcludingAssessedTax"


def row(start, end, val, filed, form="10-Q"):
    return {"start": start, "end": end, "val": val, "filed": filed, "form": form}


def facts(total, contract):
    return {TOTAL: {"units": {"USD": total}}, CONTRACT: {"units": {"USD": contract}}}


# VTSI's real SEC figures (data.sec.gov companyconcept, read Dec 30 2026)
SAME = [
    row("2025-01-01", "2025-06-30", 14139185, "2026-08-13"), row("2025-04-01", "2025-06-30", 6978938, "2026-08-13"),
    row("2025-01-01", "2025-09-30", 19489178, "2026-11-12"), row("2025-07-01", "2025-09-30", 5349993, "2026-11-12"),
    row("2026-01-01", "2026-06-30", 9237504, "2026-08-13"), row("2026-04-01", "2026-06-30", 5763358, "2026-08-13"),
    row("2026-01-01", "2026-09-30", 16860823, "2026-11-12"), row("2026-07-01", "2026-09-30", 7623319, "2026-11-12"),
]
VTSI = facts(
    SAME + [row("2025-01-01", "2025-03-31", 0, "2026-05-11"), row("2026-01-01", "2026-03-31", 93594, "2026-05-11"),
            row("2025-01-01", "2025-12-31", 185971, "2026-03-26", "10-K")],
    SAME + [row("2025-01-01", "2025-03-31", 7160247, "2026-05-11"), row("2026-01-01", "2026-03-31", 3474146, "2026-05-11"),
            row("2025-01-01", "2025-12-31", 22402188, "2026-03-26", "10-K")])


def ttm(gaap, tag):
    return sum(ns["last_4_quarters"](gaap[tag]["units"]["USD"]))


def year(total, contract, end="2025-12-31", filed="2026-02-20"):
    s = end[:4] + "-01-01"
    return facts([row(s, end, total, filed, "10-K")], [row(s, end, contract, filed, "10-K")])


def test_vtsi_old_line_gave_the_false_figure():
    assert ttm(VTSI, TOTAL) == 1337311


def test_vtsi_uses_contract_revenue():
    assert ns["pick_revenue_tag"](VTSI) == CONTRACT
    assert ttm(VTSI, CONTRACT) == 19773833


def test_total_above_contract_keeps_revenues():
    assert ns["pick_revenue_tag"](year(102.2, 100)) == TOTAL  # like OGE 2025 (1.022x)


def test_total_somewhat_below_contract_keeps_revenues():
    assert ns["pick_revenue_tag"](year(71.4, 100)) == TOTAL  # like NFG 2022 (hedging losses, 0.714x)


def test_out_of_date_contract_line_is_not_picked():
    g = year(1, 100, "2024-12-31", "2025-02-20")
    g[TOTAL]["units"]["USD"].append(row("2025-01-01", "2025-12-31", 200, "2026-02-20", "10-K"))
    assert ns["pick_revenue_tag"](g) == TOTAL


def test_small_figure_over_two_years_old_is_ignored():
    g = year(1, 100, "2022-12-31", "2023-02-20")
    for tag in (TOTAL, CONTRACT):
        g[tag]["units"]["USD"].append(row("2025-01-01", "2025-12-31", 200, "2026-02-20", "10-K"))
    assert ns["pick_revenue_tag"](g) == TOTAL


def test_no_contract_line_keeps_revenues():
    assert ns["pick_revenue_tag"]({TOTAL: VTSI[TOTAL]}) == TOTAL


def test_annual_section_drops_the_side_line_too():
    assert 'if tax_name == "us-gaap" and revenues_is_side_line(gaap_all):' in SRC
    assert '[t for t in tags_map["revenue"] if t != "Revenues"]' in SRC


def test_diamond_finder_uses_contract_revenue_for_side_line_years():
    end = "2025-12-31"
    assert diamond_screen.revenue({"us-gaap": VTSI}) == {end: 22402188}
    assert diamond_screen.revenue({"us-gaap": year(102.2, 100)}) == {end: 102.2}
    assert diamond_screen.revenue({"us-gaap": year(71.4, 100)}) == {end: 71.4}
