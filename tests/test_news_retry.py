"""Google News "429 Too Many Requests" is retried instead of losing the search (JBL, Dec 18 2026)."""
import ast
import time
from pathlib import Path

import pytest
import requests

ROOT = Path(__file__).resolve().parent.parent
tree = ast.parse((ROOT / "generate_packet.py").read_text())
nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "news_get"]
ns = {"requests": requests, "time": time}
exec(compile(ast.Module(nodes, []), "generate_packet_parts", "exec"), ns)
news_get = ns["news_get"]


class Resp:
    def __init__(self, status, retry_after=None):
        self.status_code = status
        self.headers = {"Retry-After": retry_after} if retry_after else {}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} Client Error: Too Many Requests", response=self)


def run(statuses, monkeypatch):
    calls, waits = [], []
    replies = iter(statuses)

    def fake_get(*a, **k):
        calls.append(1)
        return next(replies)

    monkeypatch.setattr(requests, "get", fake_get)
    return news_get({"q": "Jabil Inc."}, sleep=waits.append), calls, waits


def test_429_twice_then_ok(monkeypatch):
    r, calls, waits = run([Resp(429), Resp(429), Resp(200)], monkeypatch)
    assert r.status_code == 200 and len(calls) == 3 and waits == [10, 20]


def test_retry_after_used_and_capped(monkeypatch):
    r, calls, waits = run([Resp(429, "45"), Resp(429, "600"), Resp(200)], monkeypatch)
    assert waits == [45, 60]


def test_gives_up_after_4_tries(monkeypatch):
    with pytest.raises(requests.HTTPError):
        run([Resp(429)] * 4, monkeypatch)


def test_ok_first_time_no_wait(monkeypatch):
    r, calls, waits = run([Resp(200)], monkeypatch)
    assert len(calls) == 1 and waits == []
