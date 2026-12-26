"""ログインへの攻撃を、手元のまねで試す。あなたの otp.py と webauthn.py を使う。

    python3 tools/scenarios.py stuffing|phish_totp|phish_passkey|brute|clone|all

結果を1行の JSON で出す。
"""

import json
import random
import secrets
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import otp  # noqa: E402
import webauthn  # noqa: E402
from authenticator import Authenticator, Browser  # noqa: E402

REAL, PHISH = "https://shop.example", "https://shop-example.login.test"


def stuffing(n=1000, reuse=0.3, seed=1):
    """ほかのサイトからもれたパスワードの一覧で、まとめてログインを試す。"""
    rng = random.Random(seed)
    users = {f"u{i}": {"pw": secrets.token_hex(8), "totp": secrets.token_bytes(20)} for i in range(n)}
    leaked = {u: (v["pw"] if rng.random() < reuse else secrets.token_hex(8)) for u, v in users.items()}
    pw_only = sum(users[u]["pw"] == p for u, p in leaked.items())
    with_totp = sum(users[u]["pw"] == p and otp.verify(users[u]["totp"], f"{rng.randrange(10**6):06d}", time.time(), set())
                    is not None for u, p in leaked.items())
    return {"users": n, "reused_share": reuse, "password_only": pw_only, "with_totp": with_totp}


def phish_totp():
    """にせのサイトが、入力されたコードを、すぐに本物のサイトへ渡す。"""
    key = secrets.token_bytes(20)
    used = set()
    t = time.time()
    typed_on_phish = otp.totp(key, t)                 # 利用者は、にせのサイトにコードを入れてしまう
    relayed = otp.verify(key, typed_on_phish, t + 4, used)   # 4秒後に、攻撃者が本物のサイトへ
    victim_later = otp.verify(key, typed_on_phish, t + 6, used)
    return {"attacker_login": relayed is not None, "same_code_again": victim_later is not None}


def phish_passkey():
    rp = webauthn.RelyingParty("shop.example", REAL)
    auth = Authenticator()
    br = Browser(auth)
    cd, ad = br.create(REAL, "shop.example", rp.challenge(), "alice")
    cid = rp.register("alice", cd, ad)
    out = {}
    ch = rp.challenge()                                # 攻撃者が、本物のサイトから challenge を取る
    try:
        br.get(PHISH, "shop.example", ch)              # にせのページが、本物の rp_id で頼む
        out["phish_asks_real_rp"] = "browser allowed"
    except PermissionError as e:
        out["phish_asks_real_rp"] = "browser refused: " + str(e)
    try:
        br.get(PHISH, "shop-example.login.test", ch)   # にせのサイト自身の rp_id で頼む
        out["phish_own_rp"] = "got assertion"
    except LookupError as e:
        out["phish_own_rp"] = "no credential: " + str(e)
    # かりに、にせのサイト用の署名を、本物のサイトへ渡しても
    auth2 = Authenticator()
    b2 = Browser(auth2)
    b2.create(PHISH, "shop-example.login.test", secrets.token_bytes(32), "alice")
    c2, cd2, ad2, sig2 = b2.get(PHISH, "shop-example.login.test", ch)
    rp.creds[c2] = dict(rp.creds[cid])                 # 鍵の番号まで合わせたと仮定
    try:
        rp.login(c2, cd2, ad2, sig2)
        out["relay_to_real"] = "accepted"
    except webauthn.WebAuthnError as e:
        out["relay_to_real"] = "rejected: " + str(e)
    c3, cd3, ad3, sig3 = br.get(REAL, "shop.example", rp.challenge())
    out["real_login"] = rp.login(c3, cd3, ad3, sig3)
    return out


def brute(rate=100, seconds=7200, seed=2, lock=None, window=1):
    """6桁のコードを、1秒に rate 回、でたらめに試す（時計はまね）。"""
    rng = random.Random(seed)
    key = secrets.token_bytes(20)
    used = set()
    guard = otp.Lockout(lock) if lock else None
    t = 1_800_000_000.0
    for i in range(int(rate * seconds)):
        ok = otp.verify(key, f"{rng.randrange(10**6):06d}", t + i / rate, used, window=window) is not None
        if guard is not None:
            ok = guard.attempt(ok)
            if guard.locked:
                return {"rate": rate, "lock": lock, "window": window, "result": "locked", "tries": i + 1}
        if ok:
            return {"rate": rate, "lock": lock, "window": window, "result": "broken", "tries": i + 1, "seconds": round(i / rate)}
    return {"rate": rate, "lock": lock, "window": window, "result": "not broken", "tries": int(rate * seconds)}


def clone():
    rp = webauthn.RelyingParty("shop.example", REAL)
    auth = Authenticator()
    br = Browser(auth)
    cd, ad = br.create(REAL, "shop.example", rp.challenge(), "alice")
    rp.register("alice", cd, ad)
    steps = []
    for who, b in (("alice", br), ("alice", br)):
        c, cd, ad, sig = b.get(REAL, "shop.example", rp.challenge())
        steps.append([who, rp.login(c, cd, ad, sig), rp.creds[c]["sign_count"]])
    copy_b = Browser(auth.clone())
    c, cd, ad, sig = br.get(REAL, "shop.example", rp.challenge())
    steps.append(["alice", rp.login(c, cd, ad, sig), rp.creds[c]["sign_count"]])
    c, cd, ad, sig = copy_b.get(REAL, "shop.example", rp.challenge())
    try:
        steps.append(["copy", rp.login(c, cd, ad, sig), rp.creds[c]["sign_count"]])
    except webauthn.WebAuthnError as e:
        steps.append(["copy", "rejected: " + str(e)])
    return steps


def main(what="all"):
    names = ["stuffing", "phish_totp", "phish_passkey", "brute", "clone"] if what == "all" else [what]
    print(json.dumps({n: globals()[n]() for n in names}, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:])
