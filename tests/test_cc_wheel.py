"""Command Center reads the wheel-bot status page (2026-12-12): books that are UP ("+0.62%") and the renamed
"hold SPY (benchmark, with dividends)" row must both be read. Offline, no network."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "command_center"))
import build_paper as B

STATUS = """# Wheel bot paper test

Updated 2026-12-14 · started 2026-12-14 · trading stops 2027-03-12 · simulated fills on real delayed quotes, no real orders

| Book | Value | Return | Worst drawdown | Expectancy per option trade |
|---|---|---|---|---|
| wheel_only | $503,120 | +0.62% | 0.0% | n/a (none closed yet) |
| core_wheel | $496,950 | -0.61% | 0.8% | n/a (none closed yet) |
| hold SPY (benchmark, with dividends) | $501,000 | +0.20% | | |

## Open positions

- wheel_only / SPY: cash, short put 650 exp 2027-01-15 (sold $9.00)
- core_wheel / QQQ: cash
"""


def test_reads_up_book_down_book_and_benchmark(tmp_path):
    (tmp_path / "wheel-bot").mkdir()
    (tmp_path / "wheel-bot" / "STATUS.md").write_text(STATUS)
    out = {a["name"]: a for a in B.wheel(str(tmp_path))}
    up, down = out["Wheel Bot: wheel only"], out["Wheel Bot: SPY core + wheel"]
    assert (up["value"], up["pct"], up["start"]) == (503120.0, 0.62, 500000.0)
    assert (down["value"], down["pct"], down["start"]) == (496950.0, -0.61, 500000.0)
    assert up["bench"] == 0.20 and down["bench"] == 0.20
    assert up["sub"] == "1 option sold, open"
    assert down["sub"] == "Holds SPY shares · No options open"
    assert up["asof"] == "2026-12-14"
