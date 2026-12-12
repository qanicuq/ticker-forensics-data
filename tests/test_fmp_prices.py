"""fmp_bars: FMP daily bars in yf.download's shape, None on any failure so the caller uses Yahoo (Dec 12 2026).
Sample rows are FMP's real JBL answer from Dec 12 2026 (tests/fmp_sample.json)."""
import json
from pathlib import Path

import fmp_prices

EOD = json.loads((Path(__file__).resolve().parent / "fmp_sample.json").read_text())["JBL"]["eod"]


class Resp:
    def __init__(self, body, fail=False):
        self.body, self.fail = body, fail

    def raise_for_status(self):
        if self.fail:
            raise RuntimeError("HTTP 429")

    def json(self):
        return self.body


def use(monkeypatch, resp, key="k"):
    seen = {}

    def fake_get(url, params, headers, timeout):
        seen.update(url=url, params=params, headers=headers)
        return resp
    monkeypatch.setattr(fmp_prices.requests, "get", fake_get)
    monkeypatch.setattr(fmp_prices.time, "sleep", lambda s: None)
    if key:
        monkeypatch.setenv("FMP_API_KEY", key)
    else:
        monkeypatch.delenv("FMP_API_KEY", raising=False)
    return seen


def test_adjusted_bars_oldest_first(monkeypatch):
    seen = use(monkeypatch, Resp(EOD))
    df = fmp_prices.fmp_bars("JBL", "2026-12-01")
    assert seen["url"].endswith("/dividend-adjusted") and seen["headers"] == {"apikey": "k"}
    assert "apikey" not in seen["params"]  # key never in the URL
    assert [str(d.date()) for d in df.index] == ["2026-12-09", "2026-12-10", "2026-12-11"]
    assert df.iloc[-1].tolist() == [231.99, 234.79, 228.25, 233.01, 1746498]


def test_raw_bars_use_plain_columns(monkeypatch):
    raw = [{"date": "2026-12-11", "open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5, "volume": 10}]
    seen = use(monkeypatch, Resp(raw))
    df = fmp_prices.fmp_bars("X", "2026-12-01", adjusted=False)
    assert seen["url"].endswith("/full") and df.iloc[0].tolist() == [1.0, 2.0, 0.5, 1.5, 10]


def test_failures_return_none(monkeypatch):
    use(monkeypatch, Resp(EOD), key=None)
    assert fmp_prices.fmp_bars("JBL", "2026-12-01") is None  # no key
    use(monkeypatch, Resp(EOD, fail=True))
    assert fmp_prices.fmp_bars("JBL", "2026-12-01") is None  # HTTP error
    use(monkeypatch, Resp([]))
    assert fmp_prices.fmp_bars("JBL", "2026-12-01") is None  # unknown ticker
    use(monkeypatch, Resp({"Error Message": "Limit Reach"}))
    assert fmp_prices.fmp_bars("JBL", "2026-12-01") is None  # FMP error message
    use(monkeypatch, Resp([{"date": "2026-12-11", "close": 1}]))
    assert fmp_prices.fmp_bars("JBL", "2026-12-01") is None  # missing fields
