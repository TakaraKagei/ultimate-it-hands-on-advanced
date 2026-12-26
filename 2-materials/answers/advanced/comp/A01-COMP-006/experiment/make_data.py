"""01章06の練習用データ data/members.csv を作る（制作者向け）。架空の会員。

    .venv/bin/python 2-materials/answers/advanced/comp/A01-COMP-006/experiment/make_data.py
"""

import csv
import json
import unicodedata
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[6]
OUT = ROOT / "1-workspace/01-comp/06-unicode/data/members.csv"
TRUTH = Path(__file__).with_name("truth.json")

SEI = ["サトウ", "スズキ", "タカハシ", "タナカ", "ワタナベ", "イトウ", "ヤマモト", "ナカムラ", "コバヤシ", "カトウ",
       "ヨシダ", "ヤマダ", "ササキ", "ヤマグチ", "マツモト", "イノウエ", "キムラ", "ハヤシ", "サイトウ", "シミズ",
       "ヤマザキ", "モリ", "イケダ", "ハシモト", "アベ", "イシカワ", "ヤマシタ", "オガワ", "イシイ", "ハセガワ",
       "ゴトウ", "オカダ", "フジタ", "コンドウ", "ムラカミ", "エンドウ", "アオキ", "サクラ", "キタムラ", "ババ"]
MEI = ["ユイ", "ハルト", "ミカ", "ソウタ", "アオイ", "ユウト", "サクラ", "レン", "ヒナ", "ダイキ",
       "メイ", "リク", "ユナ", "ゲンキ", "アカリ", "シュン", "ナギサ", "ジュン", "ミズキ", "ケンゴ",
       "マナ", "タクミ", "ユズ", "ゴウ", "カエデ", "リョウ", "モモカ", "ガク", "シズク", "ヨウスケ"]

# 半角カナへの変換表（NFKC の逆を作る）
HALF = {}
for cp in range(0xFF66, 0xFF9E):
    full = unicodedata.normalize("NFKC", chr(cp))
    HALF[full] = chr(cp)
    for mark in ("\uff9e", "\uff9f"):
        f2 = unicodedata.normalize("NFKC", chr(cp) + mark)
        if len(f2) == 1:
            HALF.setdefault(f2, chr(cp) + mark)
HALF["ー"] = "\uff70"
HALF[" "] = " "


def to_half(s):
    return "".join(HALF.get(c, c) for c in s)


def to_hira(s):
    return "".join(chr(ord(c) - 0x60) if "\u30a1" <= c <= "\u30f6" else c for c in s)


def full_phone(p, dash):
    return "".join(chr(ord(c) + 0xFEE0) if c.isdigit() else dash for c in p.split("-")[0]) + dash + \
        dash.join("".join(chr(ord(c) + 0xFEE0) for c in part) for part in p.split("-")[1:])


VARIANTS = {
    "halfwidth": lambda k, p: (to_half(k), p),
    "hiragana": lambda k, p: (to_hira(k), p),
    "nfd": lambda k, p: (unicodedata.normalize("NFD", k), p),
    "ideographic_space": lambda k, p: (k.replace(" ", "\u3000"), p),
    "no_space": lambda k, p: (k.replace(" ", ""), p),
    "zero_width": lambda k, p: (k.replace(" ", " \u200b"), p),
    "fullwidth_phone": lambda k, p: (k, full_phone(p, "ー")),
    "phone_no_dash": lambda k, p: (k, p.replace("-", "")),
    "half_and_phone": lambda k, p: (to_half(k), full_phone(p, "－")),
}


def main():
    rng = np.random.default_rng(66)
    people = []
    phones = set()
    while len(people) < 3000:
        k = f"{SEI[rng.integers(len(SEI))]} {MEI[rng.integers(len(MEI))]}"
        p = f"090-{rng.integers(1000, 10000)}-{rng.integers(1000, 10000)}"
        if p in phones:
            continue
        phones.add(p)
        people.append((k, p))
    rows = [[k, p] for k, p in people]
    origin = list(range(len(rows)))           # 何番目の人か
    kinds = {}
    for kind, f in VARIANTS.items():
        cand = [i for i in range(len(people)) if kind != "nfd" or unicodedata.normalize("NFD", people[i][0]) != people[i][0]]
        for i in rng.choice(cand, 14, replace=False):
            rows.append(list(f(*people[int(i)])))
            origin.append(int(i))
            kinds[kind] = kinds.get(kind, 0) + 1
    order = rng.permutation(len(rows))
    out_rows, origin2 = [], []
    for new_id, j in enumerate(order, start=1001):
        out_rows.append([new_id, rows[j][0], rows[j][1], f"m{new_id}@example.com"])
        origin2.append(origin[j])
    # 1件だけ、メールにキリル文字の「а」を混ぜる（見た目は同じ）
    out_rows[57][3] = out_rows[57][3].replace("a", "\u0430", 1)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["member_id", "kana", "phone", "email"])
        w.writerows(out_rows)
    groups = {}
    for r, o in zip(out_rows, origin2):
        groups.setdefault(o, []).append(r[0])
    dup = sorted(sorted(g) for g in groups.values() if len(g) >= 2)
    same_kana = {}
    for k, p in people:
        same_kana.setdefault(k, 0)
        same_kana[k] += 1
    TRUTH.write_text(json.dumps({"rows": len(out_rows), "groups": dup, "n_groups": len(dup),
                                 "extra_rows": sum(len(g) - 1 for g in dup), "kinds": kinds,
                                 "homonym_kana": sum(1 for v in same_kana.values() if v >= 2),
                                 "cyrillic_row": out_rows[57][0]}, ensure_ascii=False), encoding="utf-8")
    print(len(out_rows), len(dup), sum(len(g) - 1 for g in dup), kinds)


if __name__ == "__main__":
    main()
