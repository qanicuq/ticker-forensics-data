"""Cheap Options Scan: monthly backup expiration, unknown earnings dates, two scans a day (Dec 2026).
Offline: made-up stocks, no network. Run: python -m pytest -q tests/test_cheap_backup.py"""
import csv
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import pytest
from test_cheap_fmp import NY, TODAY, bars, co, quote

WEEKLY = TODAY + timedelta(days=31)
MONTHLY = TODAY + timedelta(days=24)
FAR = TODAY + timedelta(days=90)
OLD = TODAY - timedelta(days=60)


def exp(day, kind):
    return {"expiration-date": str(day), "expiration-type": kind,
            "strikes": [{"strike-price": "100.0", "call": f"C{day}", "put": f"P{day}"}]}


@pytest.fixture
def world(monkeypatch, tmp_path):
    """One made-up stock, AAA. Tests change w before calling scan()."""
    w = {"exps": [exp(MONTHLY, "Regular"), exp(WEEKLY, "Weekly")], "oi": {str(WEEKLY): 5}, "gap": {},
         "next": FAR, "fmp": None, "yahoo": None, "past_fails": False}
    monkeypatch.chdir(tmp_path)
    (tmp_path / "screens").mkdir()
    monkeypatch.setattr(co, "get_sp500", lambda: ["AAA"])
    monkeypatch.setattr(co.time, "sleep", lambda s: None)
    monkeypatch.setattr(co, "fmp_bars", lambda t, start, adjusted=True: bars())
    monkeypatch.setattr(co, "fmp_get", lambda path, **p: {
        "treasury-rates": [{"date": str(TODAY), "month3": 4.37}], "quote": quote(),
        "earnings": w["fmp"] and [{"date": str(d)} for d in w["fmp"]]}.get(path))

    def tt_get(path, params):
        if path == "/market-metrics":
            items = [{"symbol": "AAA", "implied-volatility-percentile": "0.10",
                      "earnings": {"expected-report-date": str(w["next"])}}]
        elif path.endswith("/nested"):
            items = [{"option-chain-type": "Standard", "expirations": w["exps"]}]
        elif "earnings-reports" in path:
            if w["past_fails"]:
                raise OSError("no reply")
            items = []
        else:
            call, put = params["equity-option"].split(",")
            day = call[1:]
            ask = str(1.76 + w["gap"].get(day, 0))
            items = [{"symbol": "AAA", "bid": "99.98", "ask": "100.02"}] + [
                {"symbol": s, "bid": "1.70", "ask": ask, "open-interest": w["oi"].get(day, 500)} for s in (call, put)]
        return {"data": {"items": items}}
    monkeypatch.setattr(co, "tt_get", tt_get)

    class FakeYahoo:
        def __init__(self, t):
            pass

        def get_earnings_dates(self, limit=8):
            return w["yahoo"] and pd.DataFrame(index=[pd.Timestamp(d) for d in w["yahoo"]])
    monkeypatch.setattr(co.yf, "Ticker", FakeYahoo)
    return w


def scan():
    """Run one scan. Returns (AAA's page row as a list or None, the phone message or "")."""
    msg = Path("ntfy_message.txt")
    msg.unlink(missing_ok=True)
    try:
        co.main()
    except SystemExit as e:
        assert e.code == 0
    rows = [line for line in open("screens/cheap_options.md") if line.startswith("| AAA |")]
    row = [c.strip() for c in rows[0].strip().strip("|").split("|")] if rows else None
    return row, msg.read_text() if msg.exists() else ""


def test_thin_weekly_falls_back_to_monthly(world, capsys):
    row, _ = scan()  # the weekly has open interest of only 5
    assert row[2] == str(MONTHLY)
    out = capsys.readouterr().out
    assert "Turned down, closest: open interest: 1" in out and "monthly backup expiration: 1" in out


def test_wide_gap_on_weekly_falls_back_to_monthly(world):
    world["oi"], world["gap"] = {}, {str(WEEKLY): 1.0}
    assert scan()[0][2] == str(MONTHLY)


def test_good_weekly_is_still_used_first(world):
    world["oi"] = {}
    assert scan()[0][2] == str(WEEKLY)


def test_both_thin_is_not_listed(world):
    world["oi"][str(MONTHLY)] = 5
    assert scan()[0] is None


def test_monthly_is_not_tried_twice_and_other_weeklies_are_not_tried():
    m, w1, w2 = exp(TODAY + timedelta(days=30), "Regular"), exp(WEEKLY, "Weekly"), exp(MONTHLY, "Weekly")
    assert co.expirations_to_try([m, w1], TODAY) == [m]
    assert co.expirations_to_try([w1, w2], TODAY) == [w1]
    assert co.expirations_to_try([exp(TODAY + timedelta(days=53), "Regular"), w1], TODAY) == [w1]  # over 45 days


def test_earnings_between_the_two_expirations(world):
    world["next"] = MONTHLY + timedelta(days=3)  # after the monthly, before the weekly
    world["oi"] = {}
    assert scan()[0][2] == str(MONTHLY)
    world["next"] = MONTHLY  # on the monthly's last day: both are out
    assert scan()[0] is None


@pytest.mark.parametrize("fmp, yahoo, flag", [
    ([OLD], None, "Y"),          # FMP has only an old date, Yahoo has nothing
    ([OLD], [OLD], "Y"),         # both have only old dates
    (None, None, "Y"),           # neither has any date
    ([OLD], [FAR, OLD], ""),     # Yahoo knows the next date
    ([FAR, OLD], None, ""),      # FMP knows the next date
])
def test_unknown_next_report_is_marked(world, fmp, yahoo, flag):
    world.update(next=OLD, fmp=fmp, yahoo=yahoo)
    row, msg = scan()
    assert row[-1] == flag
    assert ("earnings date unknown" in msg) == (flag == "Y")


def test_yahoo_date_before_expiration_skips_the_stock(world):
    world.update(next=OLD, fmp=[OLD], yahoo=[TODAY + timedelta(days=5)])
    assert scan()[0] is None


def test_past_month_not_checked_is_marked(world):
    world.update(past_fails=True)  # next date known, but no source could check the past month
    assert scan()[0][-1] == "Y"
    world.update(fmp=[TODAY - timedelta(days=10), FAR])
    assert scan()[0] is None  # FMP shows a report 10 days ago


def test_second_scan_same_day_sends_no_repeat(world):
    assert "AAA" in scan()[1]
    row, msg = scan()
    assert row is not None and msg == ""  # still on the page, not sent again
    assert len(list(csv.DictReader(open("screens/cheap_options_alerts.csv")))) == 1
    history = list(csv.DictReader(open("screens/iv_history.csv")))
    assert len(history) == 2 and all(r["alert"] == "Y" and r["expiration"] == str(MONTHLY) for r in history)


def test_alert_from_an_earlier_day_does_not_block_today(world):
    scan()
    path = "screens/cheap_options_alerts.csv"
    text = open(path).read().replace(str(TODAY), str(TODAY - timedelta(days=1)), 1)
    open(path, "w").write(text)
    assert "AAA" in scan()[1]


def test_old_history_rows_are_kept(world):
    with open("screens/iv_history.csv", "w") as f:
        f.write("ticker,date,iv,hv20,cheap_ratio\nAVGO,2026-10-23,0.4173,0.3864,1.08\n")
    co.append_history([], datetime(2026, 12, 28, 11, 31, tzinfo=NY))
    co.append_history([{"ticker": "AAA", "iv": 0.2, "hv20": 0.4, "ratio20": 0.5, "ratio": 0.5, "ratio_ex": 0.9,
                        "iv_pct": 0.1, "expiration": "2027-01-29"}], datetime(2026, 12, 28, 11, 31, tzinfo=NY))
    assert open("screens/iv_history.csv").read().splitlines() == [
        "ticker,date,iv,hv20,cheap_ratio,time,expiration,alert", "AVGO,2026-10-23,0.4173,0.3864,1.08,,,",
        "AAA,2026-12-28,0.2,0.4,0.5,11:31,2027-01-29,"]
