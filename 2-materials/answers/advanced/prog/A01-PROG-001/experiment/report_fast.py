"""測った結果をもとに直した集計（答え合わせ用。tools/report.py と同じ結果になる）。"""

from datetime import date


def build_fast(rows, items, money):
    by_code = {it["code"]: (int(it["price"]), 100 + int(it["tax"])) for it in items}
    total = {}
    for r in rows:
        price, rate = by_code[r["item"]]
        key = (r["store"], r["time"][:10])
        total[key] = total.get(key, 0) + money(price * int(r["qty"]) * rate / 100)
    return {(s, date.fromisoformat(d)): v for (s, d), v in total.items()}
