"""11-03 の実験：自作の暗号を、攻撃者の立場で破ってみる。直した版と比べる。

    python 11-sec/03-crypto/tools/crypto_lab.py          # 全部（scrypt の測定に 30 秒ほどかかる）
    python 11-sec/03-crypto/tools/crypto_lab.py xor      # 1つだけ：xor・coupon・ecb・password・index・rotate

攻撃者は「自分で会員登録した人」（data/me.json の平文を知っている）。データは全部架空。外には何も送らない。
"""

import base64
import hashlib
import hmac
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L / "app"))
sys.path.insert(0, str(L / "tools"))
import fixed  # noqa: E402
import homemade  # noqa: E402
import make_data  # noqa: E402
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes  # noqa: E402
from cryptography.hazmat.primitives.ciphers.aead import AESGCM  # noqa: E402

OUT = L / "fixtures" / "crypto_measured.json"
PLAIN = make_data.generate()
ME = PLAIN[make_data.ME - 1]
ENC = make_data.encrypted(PLAIN)
WORDS = make_data.wordlist()


def xor(a, b):
    return bytes(x ^ y for x, y in zip(a, b))


def exp_xor():
    """自分の電話番号の平文と暗号文から鍵の流れを取り出し、全員の電話番号に当てる。"""
    mine = base64.b64decode(ENC[make_data.ME - 1]["phone_enc"])
    stream = xor(mine, ME["phone"].encode())
    got = sum(xor(base64.b64decode(e["phone_enc"]), stream).decode(errors="replace") == m["phone"] for e, m in zip(ENC, PLAIN))
    key = fixed_key = os.urandom(32)
    sealed = [fixed.seal(key, m["phone"], m["id"]) for m in PLAIN]
    raw_me = base64.b64decode(sealed[make_data.ME - 1])[12:]
    stream2 = xor(raw_me, ME["phone"].encode())
    got2 = sum(xor(base64.b64decode(s)[12:], stream2).decode(errors="replace") == m["phone"] for s, m in zip(sealed, PLAIN))
    del fixed_key
    return {"members": len(PLAIN), "homemade_recovered": got, "recovered_key_prefix": stream[:12].decode(errors="replace"),
            "fixed_recovered": got2}


def exp_coupon():
    """自分のクーポンの割引を、鍵なしで書きかえる。同じ鍵の流れで、ほかの人のクーポンも読む。"""
    mine = base64.b64decode(ENC[make_data.ME - 1]["coupon"])
    want = ME["coupon"].replace("discount=15", "discount=95")
    forged = base64.b64encode(xor(mine, xor(ME["coupon"].encode(), want.encode()))).decode()
    stream = xor(mine, ME["coupon"].encode())
    read = sum(xor(base64.b64decode(e["coupon"]), stream).decode(errors="replace") == m["coupon"][:len(stream)]
               for e, m in zip(ENC, PLAIN))
    key = os.urandom(32)
    sealed = fixed.seal(key, ME["coupon"], ME["id"])
    raw = base64.b64decode(sealed)
    flip = xor(ME["coupon"].encode(), want.encode())
    forged2 = base64.b64encode(raw[:12] + xor(raw[12:12 + len(flip)], flip) + raw[12 + len(flip):]).decode()
    other = fixed.seal(key, PLAIN[0]["coupon"], PLAIN[0]["id"])
    return {"homemade_redeem": homemade.redeem(forged), "homemade_others_read": read,
            "fixed_redeem": fixed.redeem(key, forged2, ME["id"]),
            "fixed_swap_to_other_member": fixed.redeem(key, other, ME["id"]),
            "fixed_own": fixed.redeem(key, sealed, ME["id"])}


def exp_ecb():
    """「ライブラリの AES なら安全」？ ECB で同じパスワードを暗号化すると、同じ暗号文になる。"""
    key = os.urandom(32)

    def ecb(text):
        data = text.encode()
        data += bytes([16 - len(data) % 16]) * (16 - len(data) % 16)
        e = Cipher(algorithms.AES(key), modes.ECB()).encryptor()
        return e.update(data) + e.finalize()
    ecb_ct = Counter(ecb(m["password"]) for m in PLAIN)
    gcm_ct = Counter(fixed.seal(key, m["password"], m["id"]) for m in PLAIN)
    return {"ecb_distinct": len(ecb_ct), "ecb_largest_group": max(ecb_ct.values()),
            "gcm_distinct": len(gcm_ct), "members": len(PLAIN), "plain_distinct": len({m["password"] for m in PLAIN})}


def exp_password():
    hashes = [e["password_hash"] for e in ENC]
    t = time.perf_counter()
    table = {hashlib.sha256(w.encode()).hexdigest(): w for w in WORDS}
    cracked = sum(h in table for h in hashes)
    sha_s = time.perf_counter() - t
    t = time.perf_counter()
    for i in range(200_000):
        hashlib.sha256(b"x%d" % i).digest()
    rate = 200_000 / (time.perf_counter() - t)
    groups = Counter(hashes)
    times = []
    for _ in range(3):
        t = time.perf_counter()
        fixed.hash_password("cafe123")
        times.append(time.perf_counter() - t)
    per = sorted(times)[1]
    stored = fixed.hash_password("cafe123")
    return {"members": len(hashes), "words": len(WORDS), "sha256_cracked": cracked, "sha256_seconds": round(sha_s, 4),
            "sha256_per_second": round(rate), "same_hash_groups": sum(1 for c in groups.values() if c > 1),
            "largest_same_hash": max(groups.values()),
            "scrypt_params": {"n": fixed.N, "r": fixed.R, "p": fixed.P}, "scrypt_seconds_per_hash": round(per, 3),
            "scrypt_estimated_hours_all": round(per * len(WORDS) * len(hashes) / 3600, 1),
            "scrypt_verify": [fixed.check_password("cafe123", stored), fixed.check_password("cafe124", stored)]}


def exp_index():
    """電話番号の SHA-256 の索引から、番号を総当たりで戻す。090 で始まる番号は 1 億個しかない。"""
    rate_n = 300_000
    t = time.perf_counter()
    for i in range(rate_n):
        hashlib.sha256(f"090-{i // 10000:04d}-{i % 10000:04d}".encode()).digest()
    rate = rate_n / (time.perf_counter() - t)
    target = {e["phone_index"]: m["phone"] for e, m in zip(ENC, PLAIN)}
    prefix = ME["phone"][:6]                                # 「090-75」までは知っている人を、1万×100 で探す
    t = time.perf_counter()
    found = 0
    for a in range(100):
        for b in range(10000):
            p = f"{prefix}{a:02d}-{b:04d}"
            if hashlib.sha256(p.encode()).hexdigest() in target:
                found += 1
    sub = time.perf_counter() - t
    ikey = os.urandom(32)
    return {"sha256_per_second": round(rate), "estimated_seconds_all_090": round(1e8 / rate),
            "subset": f"{prefix}xx-xxxx（100 万通り）", "subset_seconds": round(sub, 2), "subset_found": found,
            "members_in_subset": sum(m["phone"].startswith(prefix) for m in PLAIN),
            "hmac_index_example": fixed.phone_index(ikey, ME["phone"])[:16] + "…（鍵がないと作れない）"}


def exp_rotate(n=200, size=4096):
    """鍵の交換：データの鍵（DEK）を包み直すだけと、全部を暗号化し直すのとで、かかる時間を比べる。"""
    old, new = os.urandom(32), os.urandom(32)
    recs = []
    for i in range(n):
        dek = os.urandom(32)
        nonce = os.urandom(12)
        recs.append({"dek": fixed.seal(old, base64.b64encode(dek).decode(), f"r{i}"),
                     "data": nonce + AESGCM(dek).encrypt(nonce, os.urandom(size), f"r{i}".encode())})
    t = time.perf_counter()
    for i, r in enumerate(recs):
        r["dek2"] = fixed.seal(new, fixed.unseal(old, r["dek"], f"r{i}"), f"r{i}")
    rewrap = time.perf_counter() - t
    t = time.perf_counter()
    for i, r in enumerate(recs):
        dek = base64.b64decode(fixed.unseal(old, r["dek"], f"r{i}"))
        plain = AESGCM(dek).decrypt(r["data"][:12], r["data"][12:], f"r{i}".encode())
        d2 = os.urandom(32)
        nonce = os.urandom(12)
        r["data2"] = nonce + AESGCM(d2).encrypt(nonce, plain, f"r{i}".encode())
        r["dek3"] = fixed.seal(new, base64.b64encode(d2).decode(), f"r{i}")
    reenc = time.perf_counter() - t
    return {"records": n, "bytes_each": size, "rewrap_ms": round(rewrap * 1000, 1), "reencrypt_ms": round(reenc * 1000, 1),
            "bytes_rewritten_rewrap": n * len(recs[0]["dek2"]), "bytes_rewritten_reencrypt": n * (size + 28)}


EXPS = {"xor": exp_xor, "coupon": exp_coupon, "ecb": exp_ecb, "password": exp_password, "index": exp_index,
        "rotate": exp_rotate}

if __name__ == "__main__":
    names = sys.argv[1:] or list(EXPS)
    res = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    for n in names:
        res[n] = EXPS[n]()
        print(n, json.dumps(res[n], ensure_ascii=False))
    if not sys.argv[1:]:
        OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
