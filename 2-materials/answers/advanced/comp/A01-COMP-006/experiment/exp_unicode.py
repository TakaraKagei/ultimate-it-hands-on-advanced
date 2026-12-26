"""01章06の図のための実験。

    .venv/bin/python 2-materials/answers/advanced/comp/A01-COMP-006/experiment/exp_unicode.py
"""

import csv
import json
import os
import re
import sys
import tempfile
import unicodedata as U
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import textkey as T  # noqa: E402

ROOT = HERE.parents[5]
DATA = ROOT / "1-workspace/01-comp/06-unicode/data/members.csv"


def groups(rows, key):
    g = {}
    for r in rows:
        g.setdefault(key(r), []).append(int(r["member_id"]))
    return sorted(sorted(v) for v in g.values() if len(v) >= 2)


def score(found, truth):
    tset = {tuple(x) for x in truth}
    fset = {tuple(x) for x in found}
    return {"groups": len(found), "correct": len(fset & tset), "wrong": len(fset - tset)}


def main():
    rows = list(csv.DictReader(DATA.open(encoding="utf-8")))
    truth = json.loads((HERE / "truth.json").read_text(encoding="utf-8"))["groups"]
    steps = [
        ("そのまま", lambda r: (r["kana"], r["phone"])),
        ("山田さん（NFC・半角スペース・\\D）", lambda r: (U.normalize("NFC", r["kana"]).replace(" ", ""), re.sub(r"\D", "", r["phone"]))),
        ("＋ NFKC", lambda r: (U.normalize("NFKC", r["kana"]).replace(" ", ""), re.sub(r"\D", "", U.normalize("NFKC", r["phone"])))),
        ("＋ 空白・見えない文字を全部除く", lambda r: ("".join(c for c in U.normalize("NFKC", r["kana"]) if not (c.isspace() or U.category(c) == "Cf")),
                                       re.sub(r"\D", "", U.normalize("NFKC", r["phone"])))),
        ("＋ ひらがな→カタカナ（H1の鍵）", lambda r: (T.name_key(r["kana"]), T.phone_key(r["phone"]))),
        ("かなだけ（電話を見ない）", lambda r: T.name_key(r["kana"])),
    ]
    out = {"steps": []}
    for name, k in steps:
        s = score(groups(rows, k), truth)
        s["name"] = name
        out["steps"].append(s)
        print(s)
    # 山田さんの鍵が見落とす種類
    origin = {}
    mk = json.loads((HERE / "truth.json").read_text(encoding="utf-8"))
    out["truth"] = {"n_groups": mk["n_groups"], "kinds": mk["kinds"], "homonym_kana": mk["homonym_kana"]}
    # 長さ
    fam = "\U0001F468\u200d\U0001F469\u200d\U0001F467"
    samples = [("ガ（NFC）", "ガ"), ("ガ（NFD）", U.normalize("NFD", "ガ")), ("ｶﾞ（半角）", "ｶﾞ"), ("𠮷（つちよし）", "\U00020BB7"), ("é（NFD）", "e\u0301"), ("家族の絵文字", fam)]
    out["lengths"] = [{"label": a, "points": [f"U+{ord(c):04X}" for c in s], "len": len(s), "utf8": T.utf8_len(s), "utf16": T.utf16_len(s)} for a, s in samples]
    # NFKC の変化
    out["nfkc"] = [(s, U.normalize("NFC", s), U.normalize("NFKC", s)) for s in ["ｶﾞ", "ＡＢＣ１２３", "①", "㈱", "x²", "ﬁ", "™", "Ⅳ", "～", "\u3000"]]
    # ファイル名（APFS）
    with tempfile.TemporaryDirectory() as d:
        nfd = U.normalize("NFD", "ガ")
        Path(d, nfd + ".txt").write_text("x")
        listed = os.listdir(d)[0]
        out["fs"] = {"listed_is_nfd": listed == nfd + ".txt", "open_by_nfc": Path(d, "ガ.txt").exists()}
    # Python の中
    ns = {}
    exec("ﬁle = 1\nr = file", ns)
    out["python"] = {"ligature_ident": ns["r"], "int_fullwidth": int("０９０"), "re_D_keeps_fullwidth": re.sub(r"\D", "", "０９０-１"),
                     "casefold_ss": "ß".casefold()}
    print(out["fs"], out["python"])
    (HERE / "unicode.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
