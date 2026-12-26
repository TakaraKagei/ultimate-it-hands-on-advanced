"""A01-VIRT-004-H1 のチェック内容。"""

from helpers import load


def pod(name, **labels):
    return {"kind": "Pod", "metadata": {"name": name, "labels": labels}, "spec": {"image": "web:v1"}}


def test_1_セレクタ():
    a = load("apiserver")
    lab = {"app": "web", "env": "stg", "team": "cafe"}
    cases = [("app=web", True), ("app==web", True), ("app!=web", False), ("tier!=db", True), ("app=web,env=prod", False),
             ("env in (prod, stg)", True), ("env notin (prod,stg)", False), ("tier notin (db)", True), ("tier in (db)", False),
             ("team", True), ("!team", False), ("!canary", True), ("app=web,env in (prod,stg),!canary,team", True), ("", True)]
    for sel, want in cases:
        assert a.match(sel, lab) is want, f"{sel!r} → {want}"
    assert a.parse_selector("env in (a,b),x!=y") == [("env", "in", ("a", "b")), ("x", "!=", ("y",))]


def test_2_作る_読む_版():
    a = load("apiserver")
    s = a.Store()
    o = s.create(pod("web-1", app="web"))
    assert o["metadata"]["resourceVersion"] == "1" and o["metadata"]["uid"]
    s.create(pod("web-2", app="web"))
    try:
        s.create(pod("web-1"))
    except a.AlreadyExists:
        pass
    else:
        raise AssertionError("同じ名前は AlreadyExists")
    g = s.get("Pod", "web-1")
    g["spec"]["image"] = "changed"
    assert s.get("Pod", "web-1")["spec"]["image"] == "web:v1", "get は写しを返す"
    try:
        s.get("Pod", "nope")
    except a.NotFound:
        pass
    else:
        raise AssertionError("ないものは NotFound")


def test_3_楽観的な排他():
    a = load("apiserver")
    s = a.Store()
    s.create(pod("web-1"))
    x = s.get("Pod", "web-1")
    y = s.get("Pod", "web-1")
    x["spec"]["image"] = "web:v2"
    nx = s.update(x)
    assert nx["metadata"]["resourceVersion"] == "2" and nx["metadata"]["uid"] == y["metadata"]["uid"]
    y["spec"]["image"] = "web:v3"
    try:
        s.update(y)
    except a.Conflict:
        pass
    else:
        raise AssertionError("古い版での更新は Conflict（後から書いた人の変更を消さない）")
    y = s.get("Pod", "web-1")
    y["spec"]["image"] = "web:v3"
    assert s.update(y)["metadata"]["resourceVersion"] == "3", "読み直せば更新できる"


def test_4_一覧と見張り():
    a = load("apiserver")
    s = a.Store()
    s.create(pod("b", app="web"))
    s.create(pod("a", app="web"))
    s.create(pod("c", app="db"))
    s.create({"kind": "ReplicaSet", "metadata": {"name": "web", "labels": {"app": "web"}}})
    items, rv = s.list("Pod", "app=web")
    assert [i["metadata"]["name"] for i in items] == ["a", "b"] and rv == "4"
    o = s.get("Pod", "a")
    o["spec"]["image"] = "x"
    s.update(o)
    s.delete("Pod", "b")
    ev = s.watch("Pod", rv)
    assert [(e["type"], e["object"]["metadata"]["name"]) for e in ev] == [("MODIFIED", "a"), ("DELETED", "b")]
    assert [e["type"] for e in s.watch("Pod", "0")][:3] == ["ADDED"] * 3
    assert all(e["object"]["kind"] == "Pod" for e in s.watch("Pod", "0"))


def test_5_古すぎる見張り():
    a = load("apiserver")
    s = a.Store()
    for i in range(10):
        s.create(pod(f"p{i}"))
    s.compact(3)
    assert [e["object"]["metadata"]["name"] for e in s.watch("Pod", "7")] == ["p7", "p8", "p9"]
    try:
        s.watch("Pod", "2")
    except a.Gone:
        pass
    else:
        raise AssertionError("残っていない版からの見張りは Gone（一覧から取り直す）")
