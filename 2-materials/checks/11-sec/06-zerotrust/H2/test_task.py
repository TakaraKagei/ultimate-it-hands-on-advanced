"""A01-SEC-006-H2 のチェック内容。"""

import json

from helpers import TARGET, load

R = json.loads((TARGET / "fixtures" / "results.json").read_text(encoding="utf-8"))
T = R["topology"]


def test_1_届く範囲():
    s = load("segments")
    assert s.reachable(T["flat"], "laptop-alice") == ["db", "laptop-bob", "payroll", "wiki"]
    assert s.reachable(T["zt"], "laptop-alice") == ["laptop-bob", "proxy"]
    assert s.reachable(T["zt"], "payroll") == ["db", "proxy"] and s.reachable(T["zt"], "db") == ["payroll"]


def test_2_実験と比べる():
    s = load("segments")
    for m in ("flat", "zt"):
        assert s.compare_scan(T[m], "laptop-alice", R[m]["scan"]) == {"match": True, "unexpected_open": [], "unexpected_closed": []}
    assert s.compare_scan(T["zt"], "laptop-alice", {"proxy": "open", "db": "open"}) == \
        {"match": False, "unexpected_open": ["db"], "unexpected_closed": []}


def test_3_広がり():
    s = load("segments")
    net = {"wiki": "network", "payroll": "network", "db": "network"}
    assert s.blast_radius(T["flat"], "laptop-alice", net) == ["db", "laptop-alice", "payroll", "wiki"]
    ident = {k: "identity" for k in ("wiki", "payroll", "db", "proxy")}
    assert s.blast_radius(T["zt"], "laptop-alice", ident) == ["laptop-alice"]
    assert s.blast_radius(T["zt"], "laptop-alice", {"proxy": "network", "payroll": "network", "db": "network"}) == \
        ["db", "laptop-alice", "payroll", "proxy"], "入口が破られると、その先へ広がる"
    assert s.blast_radius(T["zt"], "payroll", {"db": "network"}) == ["db", "payroll"]


def test_4_記録のまとめ():
    s = load("segments")
    log = [json.loads(x) for x in (TARGET / "fixtures" / "proxy_log.jsonl").read_text(encoding="utf-8").splitlines()]
    m = s.summarize(log)
    assert m["allowed"] == 4 and m["denied"] == 8 and m["by_reason"]["ok"] == 4
    assert list(m["by_reason"]) == sorted(m["by_reason"]) and m["by_user"] == {"alice": 2, "bob": 3, "（不明）": 3}
