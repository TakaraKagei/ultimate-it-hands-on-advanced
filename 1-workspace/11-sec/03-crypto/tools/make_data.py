"""11-03 の練習用の会員データを作る（すべて架空。乱数の種を決めてあるので、毎回同じものができる）。

    python 11-sec/03-crypto/tools/make_data.py
"""

import json
import random
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L / "app"))
import homemade  # noqa: E402

BASES = ["cafe", "latte", "mocha", "coffee", "komorebi", "matcha", "tart", "sakura", "neko", "inu", "sora", "umi",
         "tokyo", "osaka", "love", "happy", "sunday", "monday", "dragon", "tiger", "pass", "password", "qwerty",
         "letmein", "welcome", "admin", "hello", "abc", "iloveyou", "princess", "soccer", "baseball", "pokemon",
         "music", "piano", "guitar", "summer", "winter", "spring", "autumn", "flower", "star", "moon", "sun",
         "apple", "orange", "banana", "lemon", "peach", "melon"]
SUFFIXES = ["", "1", "12", "123", "1234", "2025", "2026", "!", "01", "99", "777", "0000", "@1", "_jp", "x", "77",
            "2024", "11", "22", "00"]
ME = 7          # 攻撃者（自分で会員登録した人）の会員番号


def wordlist():
    return [b + s for b in BASES for s in SUFFIXES]


def generate(seed=2026):
    rng = random.Random(seed)
    words = wordlist()
    members = []
    for i in range(1, 201):
        phone = f"090-{rng.randrange(10000):04d}-{rng.randrange(10000):04d}"
        if rng.random() < 0.6:
            pw = rng.choice(words)
        else:
            pw = "".join(rng.choice("abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(12))
        coupon = f"id={i:04d};discount={rng.choice([5, 10, 15])};exp=2027-0{rng.randint(1, 6)}-28"
        members.append({"id": f"m{i:04d}", "phone": phone, "password": pw, "coupon": coupon})
    return members


def encrypted(members):
    return [{"id": m["id"], "phone_enc": homemade.xor_encrypt(m["phone"]), "phone_index": homemade.phone_index(m["phone"]),
             "password_hash": homemade.hash_password(m["password"]), "coupon": homemade.coupon_encrypt(m["coupon"])}
            for m in members]


if __name__ == "__main__":
    ms = generate()
    (L / "data" / "members.json").write_text(json.dumps(encrypted(ms), indent=1) + "\n", encoding="utf-8")
    me = ms[ME - 1]
    (L / "data" / "me.json").write_text(json.dumps({"id": me["id"], "phone": me["phone"], "coupon": me["coupon"],
                                                    "note": "自分で会員登録した攻撃者が知っている、自分の平文"},
                                                   ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (L / "data" / "wordlist.txt").write_text("\n".join(wordlist()) + "\n", encoding="utf-8")
    print("会員", len(ms), "人・単語", len(wordlist()), "個")
