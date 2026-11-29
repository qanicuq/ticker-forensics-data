"""Offline tests for tastytrade helpers in the cheap-options scan. No network."""
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cheap_options as c


def test_key_reads_dasherized():
    assert c.key({"updated-at": "dash", "updatedAt": "camel"}, "updated-at") == "dash"


def test_key_reads_camel_case():
    assert c.key({"expirationDate": "2026-07-01"}, "expiration-date") == "2026-07-01"


def test_key_missing_is_none():
    assert c.key({"bid": 1}, "updated-at") is None
    assert c.key(None, "bid") is None


def test_pick_expiration_closest_to_30_inside_window():
    today = date(2026, 6, 1)
    def exp(days, kind="Regular"):
        return {"expiration-type": kind, "expiration-date": (today + timedelta(days=days)).isoformat()}
    chosen = c.pick_expiration([
        exp(19, "Weekly"),          # too soon
        exp(20, "Regular"),         # diff 10
        exp(45, "Weekly"),          # diff 15
        exp(31, "Regular"),         # diff 1
        exp(46, "Weekly"),          # too late
    ], today)
    assert chosen["expiration-date"] == exp(31)["expiration-date"]


def test_pick_expiration_tie_keeps_earlier():
    today = date(2026, 6, 1)
    first = {"expiration-type": "Weekly", "expiration-date": (today + timedelta(days=25)).isoformat()}
    second = {"expiration-type": "Regular", "expiration-date": (today + timedelta(days=35)).isoformat()}
    assert c.pick_expiration([first, second], today) is first


def test_pick_expiration_reads_camel_case():
    today = date(2026, 6, 1)
    exp = {"expirationType": "Weekly", "expirationDate": "2026-07-01"}
    assert c.pick_expiration([exp], today) is exp


def test_tt_symbol_share_class():
    assert c.tt_symbol("BRK-B") == "BRK/B"


def test_tt_symbol_plain():
    assert c.tt_symbol("AAPL") == "AAPL"


if __name__ == "__main__":
    fns = [v for n, v in sorted(globals().items()) if n.startswith("test_") and callable(v)]
    failed = 0
    for fn in fns:
        try:
            fn()
            print("PASS", fn.__name__)
        except Exception as e:
            failed += 1
            print("FAIL", fn.__name__, type(e).__name__, e)
    print(f"{len(fns) - failed} passed, {failed} failed")
    raise SystemExit(1 if failed else 0)
