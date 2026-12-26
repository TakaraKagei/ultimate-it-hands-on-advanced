"""後輩の山田さんが書いた、会員の重なりを探すプログラム（A01-COMP-006-R1 で調べる対象）。

山田さんの報告：「Unicode の正規化（NFC）もしているので、重なりはこれで全部です。
同じ人の登録は42組でした。名前（かな）と電話番号が同じ人を、同じ人としています」

    python review/dedupe.py
"""

import csv
import re
import unicodedata
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "members.csv"


def key(row):
    kana = unicodedata.normalize("NFC", row["kana"]).replace(" ", "")
    phone = re.sub(r"\D", "", row["phone"])       # 数字以外を消す
    return kana, phone


def main():
    groups = {}
    with DATA.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            groups.setdefault(key(row), []).append(row["member_id"])
    dup = [g for g in groups.values() if len(g) >= 2]
    print(f"会員の行：{sum(len(g) for g in groups.values())}")
    print(f"同じ人の登録：{len(dup)}組")
    for g in dup[:5]:
        print("  ", g)


if __name__ == "__main__":
    main()
