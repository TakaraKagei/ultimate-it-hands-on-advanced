"""A01-SEC-003-H1 のチェック内容。"""

import base64
import json

import pytest
from helpers import TARGET, load


def test_1_封をする・開ける():
    v = load("vault")
    k = v.new_key()
    assert len(k) == 32 and k != v.new_key()
    a, b = v.seal(k, b"090-0000-0000", b"m0001"), v.seal(k, b"090-0000-0000", b"m0001")
    assert a != b, "同じ中身でも、nonce が毎回違うので暗号文は変わる"
    assert len(a) == 12 + 13 + 16 and v.unseal(k, a, b"m0001") == b"090-0000-0000"
    for bad in [a[:-1] + bytes([a[-1] ^ 1]), a[:20] + bytes([a[20] ^ 1]) + a[21:]]:
        with pytest.raises(ValueError):
            v.unseal(k, bad, b"m0001")
    with pytest.raises(ValueError):
        v.unseal(k, a, b"m0002")
    with pytest.raises(ValueError):
        v.unseal(v.new_key(), a, b"m0001")
    with pytest.raises(ValueError):
        v.unseal(k, b"short", b"m0001")


def test_2_封筒暗号():
    v = load("vault")
    ring = {"k1": v.new_key()}
    rec = v.encrypt_record(ring, "k1", "m0001", "電話 090-1111-2222")
    assert rec["kid"] == "k1" and set(rec) == {"kid", "dek", "data"}
    assert v.decrypt_record(ring, rec, "m0001") == "電話 090-1111-2222"
    with pytest.raises(ValueError):
        v.decrypt_record(ring, rec, "m0002"), "別の会員の行にコピーされたら開けない"
    raw = base64.b64decode(rec["dek"])
    assert len(raw) == 12 + 32 + 16, "DEK（32 バイト）を KEK で封をしたもの"


def test_3_鍵の交換():
    v = load("vault")
    ring = {"k1": v.new_key(), "k2": v.new_key()}
    recs = {f"m{i:04d}": v.encrypt_record(ring, "k1", f"m{i:04d}", f"中身{i}") for i in range(1, 6)}
    recs["m0009"] = v.encrypt_record(ring, "k2", "m0009", "新しい")
    new = v.rotate(ring, "k2", recs)
    assert all(r["kid"] == "k2" for r in new.values())
    assert all(new[i]["data"] == recs[i]["data"] for i in recs), "中身は暗号化し直さない"
    assert new["m0009"] == recs["m0009"] and recs["m0001"]["kid"] == "k1", "元の辞書は変えない"
    del ring["k1"]
    assert [v.decrypt_record(ring, new[i], i) for i in sorted(new)] == [f"中身{i}" for i in range(1, 6)] + ["新しい"]


def test_4_自作の暗号を破る():
    v = load("vault")
    members = json.loads((TARGET / "data" / "members.json").read_text(encoding="utf-8"))
    me = json.loads((TARGET / "data" / "me.json").read_text(encoding="utf-8"))
    mine = next(m for m in members if m["id"] == me["id"])
    ct = base64.b64decode(mine["phone_enc"])
    phones = [v.keystream_attack(ct, me["phone"].encode(), base64.b64decode(m["phone_enc"])).decode() for m in members]
    assert phones[0] == "090-1951-5234" and all(len(p) == 13 and p[3] == "-" for p in phones)
    cmine = base64.b64decode(mine["coupon"])
    other = v.keystream_attack(cmine, me["coupon"].encode(), base64.b64decode(members[0]["coupon"])).decode()
    assert other.startswith("id=0001;discount=")
