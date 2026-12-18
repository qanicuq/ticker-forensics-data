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


# ---- all searches failed: keep the last packet's headlines (JBL, Dec 18 2026: Google 503 on every search)
import json
nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "carry_over_news"]
cns = {"json": json, "Path": Path}
exec(compile(ast.Module(nodes, []), "generate_packet_parts", "exec"), cns)
carry_over_news = cns["carry_over_news"]
EMPTY = {"source": "Google News RSS", "queries": ["q"], "count": 0, "dropped_not_about_company": 0, "items": []}


def test_old_headlines_kept_and_labeled(tmp_path):
    p = tmp_path / "JBL.json"
    p.write_text(json.dumps({"generated_utc": "2026-12-18T20:00:37Z",
                             "news": {"count": 1, "dropped_not_about_company": 2, "items": [{"date": "2026-12-18", "title": "x"}]}}))
    n = carry_over_news(p, EMPTY)
    assert n["count"] == 1 and n["items"][0]["title"] == "x" and n["carried_over_from"] == "2026-12-18T20:00:37Z"
    assert "all failed" in n["note"] and n["source"] == "Google News RSS"


def test_no_old_packet_or_no_old_news_keeps_empty(tmp_path):
    assert carry_over_news(tmp_path / "none.json", EMPTY) is EMPTY
    p = tmp_path / "JBL.json"
    p.write_text(json.dumps({"generated_utc": "x", "news": {"items": []}}))
    assert carry_over_news(p, EMPTY) is EMPTY
