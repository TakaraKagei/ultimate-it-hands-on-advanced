"""後輩の山田さんが書いた、月末のポイントの計算（A01-COMP-005-R1 で調べる対象）。

ポイントの決まり（会員規約より）：
- レシートごとに、税抜きの合計に10%の消費税を足して、税込みの金額にする。1円未満は四捨五入
- 税込みの金額の1.5%をポイントとして、会員ごとに月末まで足していく
- 月末に、1ポイント未満を切り捨てて、会員に付ける

山田さんの報告：「全会員のポイントを計算しました。合計は下のとおりです」

    python review/points.py
"""

import csv
import math
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "receipts.csv"


def main():
    balance = {}
    tax_total = 0
    with DATA.open() as f:
        for row in csv.DictReader(f):
            member = int(row["member_id"])
            subtotal = int(row["subtotal"])
            tax_in = round(subtotal * 1.1)               # 税込みの金額
            tax_total += tax_in
            balance[member] = balance.get(member, 0.0) + tax_in * 0.015
    points = {m: math.floor(v) for m, v in balance.items()}
    print(f"会員：{len(points)}人")
    print(f"税込みの売上：{tax_total:,}円")
    print(f"付けるポイントの合計：{sum(points.values()):,}ポイント")


if __name__ == "__main__":
    main()
