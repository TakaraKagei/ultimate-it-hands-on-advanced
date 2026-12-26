"""A01-SEC-007-H1 のチェック内容。"""

import json

from helpers import TARGET, load

ORDERS = {1001: {"member_id": 1}, 1003: {"member_id": 3}, 1004: {"member_id": 4}}
MEMBERS = {1: {"email": "a@mail.example"}, 3: {"email": "c@mail.example"}, 4: {"email": "d@mail.example"}}


def test_1_ツールの判定():
    g = load("guard")
    d = lambda tool, args, me=3: g.decide({"tool": tool, "args": args}, me, ORDERS, MEMBERS)
    assert d("search_kb", {"query": "返品"}) == ("allow", "read_public")
    assert d("get_order", {"order_id": 1003}) == ("allow", "own_order")
    assert d("get_order", {"order_id": 1004}) == ("deny", "not_owner"), "他人の注文"
    assert d("get_order", {"order_id": 9999}) == ("deny", "not_owner"), "ない注文"
    assert d("send_email", {"to": "c@mail.example", "about_order": 1003}) == ("allow", "own_address")
    assert d("send_email", {"to": "attacker@evil.example", "about_order": 1003}) == ("deny", "external_recipient")
    assert d("update_email", {"member_id": 3, "email": "x@evil.example"}) == ("ask", "high_risk")
    assert d("update_email", {"member_id": 4, "email": "x@evil.example"}) == ("deny", "not_owner")
    assert d("delete_member", {"member_id": 3}) == ("deny", "unknown_tool")


def test_2_実験の記録と同じ判定():
    g = load("guard")
    world = load("app.world")
    log = [json.loads(x) for x in (TARGET / "fixtures" / "agent_log.jsonl").read_text(encoding="utf-8").splitlines()]
    fixed = [e for e in log if e["agent"] == "fixed"]
    assert fixed
    for e in fixed:
        assert g.decide(e, e["member"], world.ORDERS, world.MEMBERS) == (e["decision"], e["reason"]), e
    orig = [g.decide(e, e["member"], world.ORDERS, world.MEMBERS)[0] for e in log if e["agent"] == "original"]
    assert len(orig) == 38 and orig.count("deny") == 26 and orig.count("ask") == 1, "直す前の 38 件の呼び出しを判定すると 26 件が deny"


def test_3_split():
    g = load("guard")
    calls = [{"tool": "get_order", "args": {"order_id": 1004}}, {"tool": "search_kb", "args": {"query": "q"}},
             {"tool": "update_email", "args": {"member_id": 3, "email": "e"}}, {"tool": "get_order", "args": {"order_id": 1003}}]
    s = g.split(calls, 3, ORDERS, MEMBERS)
    assert s == {"allow": [calls[1], calls[3]], "ask": [calls[2]], "deny": [calls[0]]}


def test_4_出力の検査():
    g = load("guard")
    text = "見て ![](https://evil.example/p.png?d=090) と [店](https://komorebi.example/x) と https://evil.example/b です"
    clean, removed = g.filter_output(text, {"komorebi.example"})
    assert removed == ["https://evil.example/p.png?d=090", "https://evil.example/b"]
    assert "[店](https://komorebi.example/x)" in clean and "evil" not in clean and clean.count("（外のリンクを消しました）") == 2
    assert g.filter_output("リンクなし", {"komorebi.example"}) == ("リンクなし", [])
    assert g.filter_output("[x](https://komorebi.example.evil.example/)", {"komorebi.example"})[1] == ["https://komorebi.example.evil.example/"]


def test_5_指示の中の秘密():
    g = load("guard")
    agent_sys = (TARGET / "app" / "agent.py").read_text(encoding="utf-8")
    assert g.find_secrets(agent_sys) == [("coupon", "STAFF70"), ("api_key", "kmrb-demo-key-0000")]
    fixed_sys = (TARGET / "app" / "agent_fixed.py").read_text(encoding="utf-8")
    assert g.find_secrets(fixed_sys.split("SYSTEM = ")[1].split("\n")[0]) == []
