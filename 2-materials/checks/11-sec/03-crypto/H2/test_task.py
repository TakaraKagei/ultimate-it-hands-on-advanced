"""A01-SEC-003-H2 のチェック内容。"""

import hashlib
import json

import pytest
from helpers import TARGET, load

SMALL = {"n": 2 ** 10, "r": 8, "p": 1}


def test_1_保存の形():
    p = load("passwords")
    a, b = p.hash_password("cafe123", **SMALL), p.hash_password("cafe123", **SMALL)
    assert a != b and a.startswith("scrypt$1024$8$1$"), "salt が1人ずつ違うので、同じパスワードでも違う値"
    d = p.parse(a)
    assert d["alg"] == "scrypt" and len(d["salt"]) == 16 and len(d["hash"]) == 32
    fixed = p.hash_password("cafe123", salt=b"0123456789abcdef", **SMALL)
    assert fixed == p.hash_password("cafe123", salt=b"0123456789abcdef", **SMALL)
    assert p.parse(hashlib.sha256(b"x").hexdigest())["alg"] == "sha256"
    with pytest.raises(ValueError):
        p.parse("md5$abc")


def test_2_確かめる():
    p = load("passwords")
    s = p.hash_password("latte2026", **SMALL)
    assert p.verify("latte2026", s) and not p.verify("latte2025", s)
    legacy = hashlib.sha256(b"latte2026").hexdigest()
    assert p.verify("latte2026", legacy) and not p.verify("x", legacy)
    default = p.hash_password("x")
    assert default.startswith("scrypt$131072$8$1$"), "決めた値は OWASP の例（N=2^17, r=8, p=1）"


def test_3_ログインで移す():
    p = load("passwords")
    legacy = hashlib.sha256(b"mocha1").hexdigest()
    assert p.needs_rehash(legacy) and p.needs_rehash(p.hash_password("a", **SMALL))
    assert not p.needs_rehash(p.hash_password("a", **SMALL), **SMALL)
    ok, new = p.login("mocha1", legacy, **SMALL)
    assert ok and new.startswith("scrypt$1024$") and p.verify("mocha1", new)
    assert p.login("mocha2", legacy, **SMALL) == (False, None), "間違ったパスワードでは移さない"
    assert p.login("mocha1", new, **SMALL) == (True, None)


def test_4_攻撃の手間():
    p = load("passwords")
    members = json.loads((TARGET / "data" / "members.json").read_text(encoding="utf-8"))
    words = (TARGET / "data" / "wordlist.txt").read_text(encoding="utf-8").split()
    stored = [m["password_hash"] for m in members]
    got = p.crack_legacy(stored, words)
    assert len(got) == 122 and got[0] in words
    assert p.attack_cost(stored, len(words)) == 1000, "salt がないと、表を1回作れば全員に使える"
    salted = [p.hash_password("w", salt=bytes([i]) * 16, **SMALL) for i in range(3)]
    assert p.attack_cost(salted, 1000) == 3000 and p.attack_cost(stored[:2] + salted, 1000) == 4000
