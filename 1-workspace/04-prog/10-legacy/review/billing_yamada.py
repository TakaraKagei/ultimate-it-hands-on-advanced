"""山田さんの書き直し（「古いコードは読まずに、仕様書から一気に書き直した。仕様書の例はすべて通る」と言われている）。

山田さんのメモ：
- 古いコードは読みにくいので、仕様書（請求書の計算.md）だけを見て、きれいに書き直した
- 仕様書の5つの例は test_spec_yamada.py ですべて通る
- ログのファイルは誰も見ていないと思うので、書かないことにした
"""

import random
from datetime import datetime

PRICES = {"coffee": 450, "latte": 520, "cake": 480, "sandwich": 680, "tea": 400}
RANK_RATE = {"gold": 0.10, "silver": 0.05}


def parse(text):
    fields = dict(p.split("=", 1) for p in text.split(";") if "=" in p)
    return {k.strip(): v.strip() for k, v in fields.items()}


def parse_items(spec, warnings):
    lines = []
    for raw in filter(None, (s.strip() for s in spec.split(","))):
        name, _, qty = raw.partition("*")
        name = name.strip().lower()
        if name not in PRICES:
            warnings.append("メニューにない：" + name)
            continue
        try:
            q = int(qty) if qty else 1
        except ValueError:
            warnings.append("数がおかしい：" + raw)
            continue
        if q <= 0:
            warnings.append("数がおかしい：" + raw)
            continue
        lines.append([name, q, PRICES[name] * q])
    return lines


def discount(subtotal, rank, coupon, at, lines, warnings):
    d = int(subtotal * RANK_RATE.get(rank.lower(), 0))
    if coupon == "LUNCH" and 11 <= at.hour < 14:
        d += 100
    elif coupon == "HALF" and lines:
        d += max(PRICES[n] for n, _, _ in lines) // 2
    elif coupon:
        raise ValueError("知らないクーポン：" + coupon)
    return d


def calc_invoice(text):
    f = parse(text)
    if not f.get("member"):
        raise ValueError("member がない")
    at = datetime.fromisoformat(f["at"]) if "at" in f else datetime.now()
    warnings = []
    lines = parse_items(f.get("items", ""), warnings)
    subtotal = sum(t for _, _, t in lines)
    coupon = f.get("coupon", "").upper()
    disc = discount(subtotal, f.get("rank", "normal"), coupon, at, lines, warnings)
    tax = int((subtotal - disc) * 0.1)
    total = max(0, subtotal - disc + tax)
    iid = f"INV-{at:%Y%m%d}-{random.randint(1000, 9999)}"
    return {"id": iid, "member": f["member"], "lines": lines, "subtotal": subtotal, "discount": disc, "tax": tax,
            "total": total, "warnings": warnings}
