"""A01-OPS-001-H1 のチェック内容。"""

import json

from helpers import TARGET, load

FIX = TARGET / "fixtures"
AV = {"exclude_paths": ["/healthz"]}
LAT = {"paths": ["/orders"], "max_ms": 300}


def reqs(name):
    return [json.loads(x) for x in (FIX / name).read_text(encoding="utf-8").splitlines()]


def test_1_分ける():
    s = load("sli")
    assert s.classify({"path": "/healthz", "status": 200, "client_ms": 1}, AV) == "excluded"
    assert s.classify({"path": "/menu", "status": 503, "client_ms": 1}, AV) == "bad"
    assert s.classify({"path": "/menu", "status": 0, "client_ms": 2000}, AV) == "bad", "返ってこないのも失敗"
    assert s.classify({"path": "/menu", "status": 404, "client_ms": 1}, AV) == "good", "404 は利用者の間違い"
    assert s.classify({"path": "/menu", "status": 200, "client_ms": 900}, LAT) == "excluded"
    assert s.classify({"path": "/orders", "status": 200, "client_ms": 300}, LAT) == "good"
    assert s.classify({"path": "/orders", "status": 200, "client_ms": 300.1}, LAT) == "bad"
    assert s.classify({"path": "/orders", "status": 200, "client_ms": 900, "server_ms": 50}, LAT, "server_ms") == "good"


def test_2_実験の記録で数える():
    s = load("sli")
    c = reqs("requests.jsonl")
    srv = [x for x in reqs("server.jsonl") if x["status"] != "client_gone"]
    a_all, a = s.sli(c, {"exclude_paths": []}), s.sli(c, AV)
    assert (a_all["good"], a_all["bad"]) == (2378, 24) and (a["good"], a["bad"], a["excluded"]) == (2142, 24, 236)
    assert a_all["ratio"] > a["ratio"], "見回りを入れると、よく見える"
    lc, ls = s.sli(c, LAT), s.sli(srv, LAT, "server_ms")
    assert (lc["good"], lc["bad"]) == (656, 42) and (ls["good"], ls["bad"]) == (667, 31), "サーバーの記録では、待ち時間が見えない"
    assert s.sli([], AV)["ratio"] is None


def test_3_エラーバジェット():
    s = load("sli")
    r = s.budget_report(0.999, 999_000, 400)
    assert abs(r["allowed"] - 999.4) < 1e-6 and r["used"] == 400 and abs(r["remaining"] - 599.4) < 1e-6 and abs(r["used_pct"] - 40.024) < 0.01
    assert s.budget_report(0.99, 0, 0)["allowed"] == 0
    assert round(s.allowed_downtime(0.999, 30), 6) == 43.2 and round(s.allowed_downtime(0.9999, 30), 6) == 4.32
    assert round(s.allowed_downtime(0.99, 7), 6) == 100.8


def test_4_分位点():
    s = load("sli")
    assert s.percentile([5, 1, 3, 2, 4], 50) == 3 and s.percentile([5, 1, 3, 2, 4], 100) == 5 and s.percentile([5, 1, 3, 2, 4], 1) == 1
    assert s.percentile(list(range(1, 101)), 99) == 99
    c = reqs("requests.jsonl")
    assert s.percentile([x["client_ms"] for x in c if x["path"] == "/orders"], 99) == 330.6
