"""A01-SEC-003-H2 の模範解答：パスワードを scrypt で保存し、古い SHA-256 から移す。"""

import base64
import hashlib
import hmac
import os
import re

N, R, P = 2 ** 17, 8, 1       # OWASP の Password Storage Cheat Sheet の scrypt の例


def _scrypt(pw, salt, n, r, p):
    return hashlib.scrypt(pw.encode(), salt=salt, n=n, r=r, p=p, maxmem=2 * 128 * r * (n + p) + 2 ** 20, dklen=32)


def hash_password(pw, n=N, r=R, p=P, salt=None):
    """"scrypt$n$r$p$salt$hash"（salt と hash は base64）。salt を渡さなければ 16 バイトをランダムに作る。"""
    salt = os.urandom(16) if salt is None else salt
    h = _scrypt(pw, salt, n, r, p)
    return f"scrypt${n}${r}${p}${base64.b64encode(salt).decode()}${base64.b64encode(h).decode()}"


def parse(stored):
    """{"alg": "scrypt", "n", "r", "p", "salt", "hash"} か、16進64文字なら {"alg": "sha256", "hash"}。
    どちらでもなければ ValueError。"""
    if re.fullmatch(r"[0-9a-f]{64}", stored):
        return {"alg": "sha256", "hash": bytes.fromhex(stored)}
    parts = stored.split("$")
    if len(parts) != 6 or parts[0] != "scrypt":
        raise ValueError("読めない形")
    return {"alg": "scrypt", "n": int(parts[1]), "r": int(parts[2]), "p": int(parts[3]),
            "salt": base64.b64decode(parts[4]), "hash": base64.b64decode(parts[5])}


def verify(pw, stored):
    """合っていれば True。比べるのは hmac.compare_digest。"""
    d = parse(stored)
    got = hashlib.sha256(pw.encode()).digest() if d["alg"] == "sha256" else _scrypt(pw, d["salt"], d["n"], d["r"], d["p"])
    return hmac.compare_digest(got, d["hash"])


def needs_rehash(stored, n=N, r=R, p=P):
    """sha256 か、scrypt でも n・r・p のどれかが決めた値より小さければ True。"""
    d = parse(stored)
    return d["alg"] != "scrypt" or d["n"] < n or d["r"] < r or d["p"] < p


def login(pw, stored, n=N, r=R, p=P):
    """(合っているか, 保存し直す値か None)。合っていて needs_rehash なら、新しい値を作って返す。"""
    if not verify(pw, stored):
        return False, None
    return True, (hash_password(pw, n, r, p) if needs_rehash(stored, n, r, p) else None)


def crack_legacy(stored_list, words):
    """sha256 の行だけを、単語の表で戻す。{行の番号: 単語}。表は1回作るだけ（salt がないので全員に使える）。"""
    table = {hashlib.sha256(w.encode()).hexdigest(): w for w in words}
    return {i: table[s] for i, s in enumerate(stored_list) if s in table}


def attack_cost(stored_list, n_words):
    """全員に n_words 個の単語を試すのに要るハッシュの計算の回数。
    sha256 の行は全部で1つの表（n_words 回）で済む。scrypt の行は salt が1人ずつ違うので、1行ごとに n_words 回。"""
    legacy = any(parse(s)["alg"] == "sha256" for s in stored_list)
    return (n_words if legacy else 0) + n_words * sum(parse(s)["alg"] == "scrypt" for s in stored_list)
