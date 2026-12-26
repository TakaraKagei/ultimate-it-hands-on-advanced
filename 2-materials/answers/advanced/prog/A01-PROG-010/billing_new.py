"""請求書の計算を、小さな関数に分けたもの（A01-PROG-010-H2 の模範解答）。

legacy/billing.py と同じ動きをする（変なところも、そのまま残す）。直すかどうかは、別に決める。
"""

import random
from datetime import datetime
from pathlib import Path

LOG = Path("out/billing.log")
PRICES = {"coffee": 450, "latte": 520, "cake": 480, "sandwich": 680, "tea": 400}
MAX_QTY = 20
TAX_RATE = 0.1


def parse_fields(text):
    fields = {}
    for part in text.split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            fields[k.strip()] = v.strip()
    return fields


def parse_qty(item):
    """'cake*2' → ('cake', 2)。数が読めなければ None。"""
    if "*" not in item:
        return item, 1
    name, q = item.split("*", 1)
    try:
        return name, int(q)
    except ValueError:
        return name, None


def read_line(item, warnings):
    """品物1つ。使えれば [名前, 数, 金額]、使えなければ None（warnings に理由を足す）。"""
    name, q = parse_qty(item)
    if q is None:
        warnings.append("数がおかしい：" + item)
        return None
    name = name.strip().lower()
    if name not in PRICES:
        warnings.append("メニューにない：" + name)
        return None
    if q <= 0:
        warnings.append("数がおかしい：" + item)
        return None
    if q > MAX_QTY:
        q = MAX_QTY
        warnings.append(f"{MAX_QTY}個まで：" + name)
    return [name, q, PRICES[name] * q]


def read_lines(items_text, warnings):
    lines = []
    for raw in items_text.split(","):
        item = raw.strip()
        if item:
            line = read_line(item, warnings)
            if line:
                lines.append(line)
    return lines


def rank_discount(subtotal, rank):
    # 大文字の "GOLD" は割引にならない（今までの動き）
    if rank == "gold":
        return int(subtotal * 0.1)
    if rank == "silver":
        return round(subtotal * 0.05)   # round は .5 を偶数に丸める（今までの動き）
    return 0


def coupon_discount(coupon, at, subtotal, top_price, warnings):
    c = coupon.upper()
    if c == "LUNCH":
        return 100 if 11 <= at.hour < 14 and subtotal > 0 else 0
    if c == "HALF":
        return top_price // 2
    warnings.append("知らないクーポン：" + c)
    return 0


def line_tax(lines):
    # 税は、割引の前の金額で、行ごとに切り捨てる（今までの動き）
    return sum(int(t * TAX_RATE) for _, _, t in lines)


def write_log(path, iid, member, total):
    path = Path(path)
    path.parent.mkdir(exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(f"{iid}\t{member}\t{total}\n")


def calc_invoice(text, *, now=datetime.now, rng=random, log_path=None):
    fields = parse_fields(text)
    member = fields.get("member", "")
    if member == "":
        raise ValueError("member がない")
    at = datetime.fromisoformat(fields["at"]) if "at" in fields else now()
    warnings = []
    lines = read_lines(fields.get("items", ""), warnings)
    subtotal = sum(t for _, _, t in lines)
    top = max((PRICES[n] for n, _, _ in lines), default=0)
    disc = rank_discount(subtotal, fields.get("rank", "normal"))
    if "coupon" in fields:
        disc += coupon_discount(fields["coupon"], at, subtotal, top, warnings)
    tax = line_tax(lines)
    total = max(0, subtotal - disc + tax)
    iid = f"INV-{at:%Y%m%d}-{rng.randint(1000, 9999)}"
    write_log(LOG if log_path is None else log_path, iid, member, total)
    return {"id": iid, "member": member, "lines": lines, "subtotal": subtotal, "discount": disc, "tax": tax,
            "total": total, "warnings": warnings}
