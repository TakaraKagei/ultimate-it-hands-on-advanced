"""A01-SEC-006-H1 のチェック内容。"""

import json

from helpers import TARGET, load

KEY = b"idp-key-for-test"
NOW = 1_800_000_000
DEV = {"dev-a": {"key": "11" * 32, "os": 16, "disk_encrypted": True},
       "dev-b": {"key": "22" * 32, "os": 16, "disk_encrypted": True}}
POL = {"wiki": {"groups": ["eng", "hr"]}, "payroll": {"groups": ["hr"]}}


def req(z, path, tok, dev="dev-a", key=None, ts=NOW):
    key = key or DEV.get(dev, {"key": "33" * 32})["key"]
    return {"path": path, "token": tok, "device": dev, "device_time": str(ts), "device_proof": z.device_proof(key, "GET", path, ts)}


def test_1_トークン():
    z = load("zt_policy")
    t = z.make_token(KEY, {"sub": "a", "groups": ["eng"], "device": "dev-a", "exp": NOW + 60})
    assert t.count(".") == 1
    assert z.verify_token(KEY, t, NOW) == ({"sub": "a", "groups": ["eng"], "device": "dev-a", "exp": NOW + 60}, "ok")
    assert z.verify_token(KEY, t, NOW + 60) == (None, "token_expired")
    assert z.verify_token(b"other", t, NOW)[1] == "token_bad_signature"
    assert z.verify_token(KEY, "abc", NOW)[1] == "token_malformed"
    body, sig = t.split(".")
    assert z.verify_token(KEY, body[:-2] + "xx." + sig, NOW)[1] == "token_bad_signature"


def test_2_端末の証明():
    z = load("zt_policy")
    p = z.device_proof("11" * 32, "GET", "/wiki", 123)
    assert len(p) == 64 and p != z.device_proof("11" * 32, "GET", "/wiki", 124) and p != z.device_proof("22" * 32, "GET", "/wiki", 123)


def test_3_判定():
    z = load("zt_policy")
    ta = z.make_token(KEY, {"sub": "a", "groups": ["eng"], "device": "dev-a", "exp": NOW + 60})
    tb = z.make_token(KEY, {"sub": "b", "groups": ["hr"], "device": "dev-b", "exp": NOW + 60})
    d = lambda r, devs=DEV: z.decide(r, devs, POL, KEY, NOW)
    assert d({"path": "/wiki", "token": ""}) == (401, "no_token")
    assert d(req(z, "/wiki", ta)) == (200, "ok")
    assert d(req(z, "/payroll", ta)) == (403, "group")
    assert d(req(z, "/payroll", tb)) == (403, "device_mismatch"), "盗んだトークンを自分の端末で使う"
    assert d(req(z, "/payroll", tb, dev="dev-b", key="11" * 32)) == (403, "bad_device_proof"), "端末の名前だけまねる"
    assert d(req(z, "/payroll", tb, dev="dev-b")) == (200, "ok")
    assert d(req(z, "/db", tb, dev="dev-b")) == (403, "no_policy")
    assert d(req(z, "/wiki", ta, ts=NOW - 31)) == (403, "bad_device_proof"), "古い証明の使い回し"
    old = {**DEV, "dev-a": {**DEV["dev-a"], "os": 13}}
    assert d(req(z, "/wiki", ta), old) == (403, "device_posture")
    plain = {**DEV, "dev-a": {**DEV["dev-a"], "disk_encrypted": False}}
    assert d(req(z, "/wiki", ta), plain) == (403, "device_posture")
    tc = z.make_token(KEY, {"sub": "c", "groups": ["eng"], "device": "dev-c", "exp": NOW + 60})
    assert d(req(z, "/wiki", tc, dev="dev-c")) == (403, "unknown_device")


def test_4_実験の記録と同じ理由():
    z = load("zt_policy")
    log = [json.loads(x) for x in (TARGET / "fixtures" / "proxy_log.jsonl").read_text(encoding="utf-8").splitlines()]
    assert {e["reason"] for e in log} <= set(z.ORDER), "ORDER に、入口が使った理由が全部ある"
    assert z.ORDER[0] == "no_token" and z.ORDER[-1] == "ok"
