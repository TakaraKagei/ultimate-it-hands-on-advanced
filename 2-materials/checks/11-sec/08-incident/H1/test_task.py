"""A01-SEC-008-H1 のチェック内容。"""

from datetime import datetime, timezone

from helpers import TARGET, load

LOGS = TARGET / "logs"


def read(name):
    return (LOGS / name).read_text(encoding="utf-8").splitlines()


def test_1_読む():
    t = load("timeline")
    au = t.parse_auth(read("auth.jsonl"))
    ac = t.parse_access(read("access.log"))
    ad = t.parse_audit(read("admin_audit.jsonl"))
    assert (len(au), len(ac), len(ad)) == (970, 2113, 8)
    assert au[0]["source"] == "auth" and au[0]["time"].tzinfo is not None
    e = [x for x in ac if x["path"] == "/admin/export/members.csv"][0]
    assert (e["user"], e["ip"], e["method"], e["status"], e["bytes"]) == ("tok_7f3a", "198.51.100.23", "GET", 200, 2184733)
    assert ad[0]["what"] == "api_token_created" and ad[0]["target"] == "tok_7f3a"


def test_2_時刻を_UTC_にそろえる():
    t = load("timeline")
    ac = t.parse_access(read("access.log"))
    tok = [x for x in ac if x["path"] == "/admin/api-tokens"][0]
    assert tok["time"] == datetime(2026, 12, 20, 2, 31, 5, tzinfo=timezone.utc), "access.log は日本時間（+0900）"
    ad = t.parse_audit(read("admin_audit.jsonl"))
    assert tok["time"] == ad[0]["time"], "Web の記録と管理画面の記録で、トークンを作った時刻が一致する"


def test_3_ならべる():
    t = load("timeline")
    ev = t.merge(t.parse_auth(read("auth.jsonl")), t.parse_access(read("access.log")), t.parse_audit(read("admin_audit.jsonl")))
    assert len(ev) == 3091
    assert all(a["time"] <= b["time"] for a, b in zip(ev, ev[1:]))
    tok = [i for i, e in enumerate(ev) if e["time"] == datetime(2026, 12, 20, 2, 31, 5, tzinfo=timezone.utc)]
    assert [ev[i]["source"] for i in tok] == ["access", "audit"], "同じ時刻は auth → access → audit"
    sato = [e for e in ev if e["user"] == "sato" and e["ip"] == "203.0.113.42"]
    assert sato[0]["source"] == "auth" and sato[0]["what"] == "ok", "乗っ取りはログインから始まる"


def test_4_攻撃の_IP_と乗っ取られた人():
    t = load("timeline")
    au = t.parse_auth(read("auth.jsonl"))
    st = t.stuffing_ips(au)
    assert sorted(st) == ["198.51.100.23", "203.0.113.17", "203.0.113.42", "203.0.113.5", "203.0.113.88"]
    assert st["203.0.113.42"] == {"attempts": 73, "users": 72, "success": ["sato"]}
    assert sum(v["attempts"] for v in st.values()) == 365
    assert t.stuffing_ips(au, min_users=1000) == {}
    assert t.compromised(au, list(st)) == ["member0123", "member0456", "sato"]
    assert t.compromised(au, ["192.0.2.2"]) == ["suzuki"]
