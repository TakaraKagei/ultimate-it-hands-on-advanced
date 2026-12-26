"""店ごと・日ごとの売上の集計（遅い。どこが遅いかを測るためのもの）。

    python3 tools/report.py              # out/orders.csv を集計して、上の数行を出す
"""

import csv
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "out"


def load_items():
    with (OUT / "items.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def find_item(items, code):
    for it in items:
        if it["code"] == code:
            return it
    raise KeyError(code)


def parse_day(text):
    return datetime.strptime(text, "%Y-%m-%d %H:%M:%S").date()


def money(x):
    return int(Decimal(x).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def with_tax(price, qty, rate):
    return money(price * qty * (100 + int(rate)) / 100)


def build(rows, items):
    total = {}
    for r in rows:
        it = find_item(items, r["item"])
        key = (r["store"], parse_day(r["time"]))
        total[key] = total.get(key, 0) + with_tax(int(it["price"]), int(r["qty"]), it["tax"])
    return total


def main():
    items = load_items()
    with (OUT / "orders.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    total = build(rows, items)
    for k in sorted(total)[:5]:
        print(k[0], k[1], total[k])
    return total


if __name__ == "__main__":
    main()
