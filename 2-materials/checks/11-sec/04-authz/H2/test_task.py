"""A01-SEC-004-H2 のチェック内容。"""

import json
import sys

from helpers import TARGET, load

sys.path.insert(0, str(TARGET / "app"))
from data import EMPLOYEES, ORDERS, STORES, USERS, resource  # noqa: E402

ACTS = ["sales:read", "order:read", "order:refund", "employee:read_salary", "menu:update"]


def setup():
    p, m = load("policy"), load("audit_matrix")
    po = p.load(TARGET / "policy" / "policy.yaml")
    res = {"sales:read": [resource("store", s) for s in STORES], "order:read": [resource("order", o) for o in ORDERS],
           "order:refund": [resource("order", o) for o in ORDERS],
           "employee:read_salary": [resource("employee", e) for e in EMPLOYEES], "menu:update": [resource("store", s) for s in STORES]}
    exp = m.expected(po, p.evaluate, list(USERS.values()), res, ACTS)
    mx = json.loads((TARGET / "fixtures" / "matrix.json").read_text(encoding="utf-8"))
    return p, m, po, exp, mx


def test_1_期待の表():
    p, m, po, exp, mx = setup()
    assert len(exp) == 102 and sum(exp.values()) == 42
    assert exp[("area_east", "sales:read", "s2")] and not exp[("area_east", "sales:read", "s3")]


def test_2_直した版と比べる():
    p, m, po, exp, mx = setup()
    d = m.diff(exp, m.measured(mx["fixed"]["rows"]))
    assert d == {"leak": [], "broken": [], "missing": []}


def test_3_今の版の漏れ():
    p, m, po, exp, mx = setup()
    d = m.diff(exp, m.measured(mx["original"]["rows"]))
    assert len(d["leak"]) == 40 and len(d["broken"]) == 5 and d["missing"] == []
    assert m.by_action(d["leak"]) == {"employee:read_salary": 13, "menu:update": 7, "order:read": 5, "order:refund": 10,
                                      "sales:read": 5}
    assert d["broken"][0] == ("area_east", "order:read", "o1")
    assert m.diff({("a", "x", "1"): True}, {})["missing"] == [("a", "x", "1")]


def test_4_使っていない権限():
    p, m, po, exp, mx = setup()
    log = [json.loads(line) for line in (TARGET / "fixtures" / "access_log.jsonl").read_text(encoding="utf-8").splitlines()]
    assert m.unused_permissions(po, log) == [("area_manager", "order:read"), ("auditor", "order:read")]
    assert m.unused_permissions(po, []) [0] == ("area_manager", "order:read")
