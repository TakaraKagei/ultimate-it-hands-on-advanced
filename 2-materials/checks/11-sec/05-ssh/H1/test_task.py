"""A01-SEC-005-H1 のチェック内容。"""

import json
from datetime import datetime, timedelta

from helpers import TARGET, load

F = TARGET / "fixtures"


def cert(name):
    return load("certs").parse_cert((F / f"{name}-cert.txt").read_text(encoding="utf-8"))


def test_1_証明書を読む():
    c = cert("suzuki-1")
    assert c["type"] == "user" and c["key_id"] == "suzuki@komorebi" and c["serial"] == 1
    assert c["principals"] == ["jump", "deploy"] and c["critical"] == {}
    assert "permit-agent-forwarding" in c["extensions"] and len(c["extensions"]) == 5
    assert isinstance(c["valid_from"], datetime) and c["valid_to"] - c["valid_from"] == timedelta(hours=8, minutes=5)
    t = cert("tanaka-3")
    assert t["principals"] == ["jump", "readonly"] and t["serial"] == 3
    forever = load("certs").parse_cert("x:\n        Type: ssh-ed25519-cert-v01@openssh.com host certificate\n"
                                       "        Key ID: \"h\"\n        Serial: 0\n        Valid: forever\n"
                                       "        Principals: (none)\n        Critical Options: (none)\n        Extensions: (none)\n")
    assert forever["type"] == "host" and forever["valid_to"] is None and forever["principals"] == []


def test_2_入れるかを判定する():
    d = load("certs").decide
    c1, c2, c3 = cert("suzuki-1"), cert("suzuki-2"), cert("tanaka-3")
    now = c1["valid_from"] + timedelta(minutes=6)
    assert d(c1, "deploy", now, {"deploy"}) == (True, "ok")
    assert d(c2, "deploy", now, {"deploy"}) == (False, "expired")
    assert d(c3, "deploy", now, {"deploy"}) == (False, "no_principal")
    assert d(c3, "jump", now, {"jump"}) == (True, "ok")
    assert d(c1, "deploy", now, {"deploy"}, revoked_serials={1}) == (False, "revoked")
    assert d(c3, "jump", now, {"jump"}, revoked_ids={"tanaka@komorebi"}) == (False, "revoked")
    assert d(c1, "deploy", c1["valid_from"] - timedelta(seconds=1), {"deploy"}) == (False, "not_yet_valid")
    assert d(c1, "deploy", c1["valid_to"], {"deploy"}) == (False, "expired")


def test_3_実験の結果と合う():
    d = load("certs").decide
    res = json.loads((F / "results.json").read_text(encoding="utf-8"))
    c1, c2, c3 = cert("suzuki-1"), cert("suzuki-2"), cert("tanaka-3")
    now = c1["valid_from"] + timedelta(minutes=6)
    assert d(c1, "deploy", now, {"deploy"})[0] == res["suzuki_cert"]["ok"]
    assert d(c2, "jump", now, {"jump"})[0] == res["suzuki_expired"]["ok"]
    assert d(c3, "deploy", now, {"deploy"})[0] == res["tanaka_wrong_principal"]["ok"]
    assert d(c1, "jump", now, {"jump"}, {1}, {"tanaka@komorebi"})[0] == res["suzuki_after_revoke"]["ok"]


def test_4_記録を読む():
    c = load("certs")
    ev = c.parse_log((F / "sshd.log").read_text(encoding="utf-8").splitlines())
    assert len(ev) == 16
    assert c.who(ev) == {"suzuki@komorebi": 6, "（だれか分からない）": 4, "tanaka@komorebi": 2}
    refused = [e for e in ev if e["result"] == "refused"]
    assert sorted(e["reason"] for e in refused) == ["Certificate does not contain an authorized principal",
                                                     "Certificate invalid: expired"]
    assert sum(e["result"] == "revoked" for e in ev) == 2
    first = next(e for e in ev if e["method"] == "cert" and e["result"] == "accepted")
    assert first["user"] == "deploy" and first["serial"] == 1
