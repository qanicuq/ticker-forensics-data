"""McMillan's buying test in the Cheap Options Scan (user, 2026-12-12): IV must be cheap against the 10-, 20-, 50-
and 100-day historical volatility and low against the stock's own past year of IV. Offline, no network."""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cheap_options as c


def closes_with(daily_moves):
    """Closes starting at 100 that move by the given daily log returns (oldest first)."""
    return pd.Series(100 * np.exp(np.cumsum([0.0] + list(daily_moves))))


def test_hv_matches_hand_calculation():
    moves = [0.01, -0.01] * 50  # 100 returns alternating +1% / -1%
    s = closes_with(moves)
    r = np.array(moves[-10:])
    expected = float(np.std(r, ddof=1) * math.sqrt(252))
    assert abs(c.hv(s, 10) - expected) < 1e-9
    assert c.hv(s, 100) is not None


def test_hv_needs_enough_days():
    s = closes_with([0.01, -0.01] * 25)  # 51 closes
    assert c.hv(s, 50) is not None
    assert c.hv(s, 100) is None


def test_hv_flat_stock_is_none():
    assert c.hv(pd.Series([50.0] * 30), 20) is None


def test_iv_percentile_reads_fraction():
    assert c.iv_percentile({"implied-volatility-percentile": "0.12"}) == 0.12
    assert c.iv_percentile({"impliedVolatilityPercentile": 0.5}) == 0.5


def test_iv_percentile_missing_or_bad_is_none():
    assert c.iv_percentile(None) is None
    assert c.iv_percentile({}) is None
    assert c.iv_percentile({"implied-volatility-percentile": ""}) is None
    assert c.iv_percentile({"implied-volatility-percentile": "85.8"}) is None  # not a fraction: don't guess


def row(ratio=0.70, ratio_ex=0.70, iv_pct=0.10):
    return {"ratio": ratio, "ratio_ex": ratio_ex, "iv_pct": iv_pct}


def test_cheap_needs_all_three():
    assert c.is_cheap(row())
    assert not c.is_cheap(row(ratio=0.76))       # not cheap against the lowest of the four volatilities
    assert not c.is_cheap(row(ratio_ex=0.80))    # only cheap because of one big move day
    assert not c.is_cheap(row(iv_pct=0.40))      # option prices high for this stock's past year


def test_edges_count_as_cheap():
    assert c.is_cheap(row(ratio=0.75, ratio_ex=0.75, iv_pct=0.25))


def test_unknown_iv_history_passes_but_is_flagged():
    r = row(iv_pct=None)
    assert c.is_cheap(r)
    assert c.alert_iv_pct(r) == " (IV history unknown — check)"
    assert c.alert_iv_pct(row(iv_pct=0.08)) == ", IV at 8th percentile of its past year"


def test_ratio_uses_lowest_volatility():
    # A stock calm for 10 days after a wild stretch: HV10 is the lowest, so it sets the ratio.
    moves = [0.03, -0.03] * 45 + [0.002, -0.002] * 5
    s = closes_with(moves)
    hvs = {n: c.hv(s, n) for n in c.HV_DAYS}
    assert min(hvs.values()) == hvs[10]
    iv = 0.20  # cheap against HV20/50/100 (0.35-0.45) but not against HV10 (0.03)
    assert iv / hvs[20] < 0.75 and iv / min(hvs.values()) > 0.75
