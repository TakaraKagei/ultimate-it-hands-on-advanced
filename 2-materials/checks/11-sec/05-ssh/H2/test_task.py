"""A01-SEC-005-H2 のチェック内容。"""

import json
from datetime import datetime

import pytest
from helpers import TARGET, load

F = TARGET / "fixtures"
NOW = datetime(2026, 12, 26, 21, 0)


def roster():
    return load("access_plan").load(F / "roster.yaml")


def test_1_principals():
    a = load("access_plan")
    r = roster()
    assert a.principals_for("suzuki", r) == ["deploy", "jump"] and a.principals_for("tanaka", r) == ["jump", "readonly"]
    assert a.principals_for("ishikawa", r) == [] and a.principals_for("nobody", r) == []


def test_2_発行の引数():
    a = load("access_plan")
    r = roster()
    args = a.sign_args("suzuki", "prod", r, NOW, 201)
    assert args == ["-s", "user_ca", "-I", "suzuki@komorebi", "-n", "deploy,jump", "-V", "20261226205500:20261227050000",
                    "-z", "201", "-O", "clear", "-O", "permit-pty", "-O", "permit-port-forwarding"]
    st = a.sign_args("kimura", "staging", r, NOW, 202, ca="ca2")
    assert st == ["-s", "ca2", "-I", "kimura@komorebi", "-n", "jump", "-V", "20261226205500:20261227210000", "-z", "202"]
    for bad in [("ishikawa", "prod"), ("suzuki", "moon")]:
        with pytest.raises(ValueError):
            a.sign_args(*bad, r, NOW, 1)


def test_3_失効の一覧():
    a = load("access_plan")
    issued = json.loads((F / "issued.json").read_text(encoding="utf-8"))
    assert a.krl_spec(issued, roster(), NOW) == "serial: 102\n", "辞めた人の、まだ期限の来ていない証明書だけ"
    assert a.krl_spec(issued, roster(), datetime(2026, 12, 27, 0, 0)) == ""
    issued.append({"serial": 99, "key_id": "ghost@komorebi", "valid_to": "2027-01-01T00:00:00"})
    assert a.krl_spec(issued, roster(), NOW) == "serial: 99\nserial: 102\n"


def test_4_残っている鍵():
    a = load("access_plan")
    files = {p.name: p.read_text() for p in (F / "authorized_keys").iterdir()}
    assert a.stale_keys(files, roster()) == [("app", "ishikawa@old-laptop"), ("bastion", "ishikawa@old-laptop"),
                                             ("db", "ishikawa@old-laptop")]
    assert a.stale_keys({"x": "ssh-ed25519 AAAA ghost@pc\n\n# memo\n"}, roster()) == [("x", "ghost@pc")]
