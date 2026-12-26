# 請求書の計算（2014年から使われている。書いた人はもういない。テストはない）
# 「怖いので誰も触らない」と言われている
import random
from datetime import datetime
from pathlib import Path

LOG = Path("out/billing.log")
COUNT = 0
P = {"coffee": 450, "latte": 520, "cake": 480, "sandwich": 680, "tea": 400}


def calc_invoice(text):
    global COUNT
    d = {}
    for part in text.split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            d[k.strip()] = v.strip()
    if "member" not in d or d["member"] == "":
        raise ValueError("member がない")
    if "at" in d:
        at = datetime.fromisoformat(d["at"])
    else:
        at = datetime.now()
    rank = d.get("rank", "normal")
    lines = []
    warnings = []
    sub = 0
    tax = 0
    top = 0
    if d.get("items", "") != "":
        for it in d["items"].split(","):
            it = it.strip()
            if it == "":
                continue
            if "*" in it:
                name, q = it.split("*", 1)
                try:
                    q = int(q)
                except ValueError:
                    warnings.append("数がおかしい：" + it)
                    continue
            else:
                name = it
                q = 1
            name = name.strip().lower()
            if name in P:
                if q > 0:
                    if q > 20:
                        q = 20
                        warnings.append("20個まで：" + name)
                    t = P[name] * q
                    lines.append([name, q, t])
                    sub = sub + t
                    tax = tax + int(t * 0.1)
                    if P[name] > top:
                        top = P[name]
                else:
                    warnings.append("数がおかしい：" + it)
            else:
                warnings.append("メニューにない：" + name)
    disc = 0
    if rank == "gold":
        disc = int(sub * 0.1)
    elif rank == "silver":
        disc = round(sub * 0.05)
    if "coupon" in d:
        c = d["coupon"].upper()
        if c == "LUNCH":
            if at.hour >= 11 and at.hour < 14:
                if sub > 0:
                    disc = disc + 100
        elif c == "HALF":
            disc = disc + top // 2
        else:
            warnings.append("知らないクーポン：" + c)
    total = sub - disc + tax
    if total < 0:
        total = 0
    COUNT = COUNT + 1
    iid = "INV-" + at.strftime("%Y%m%d") + "-" + str(random.randint(1000, 9999))
    LOG.parent.mkdir(exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(iid + "\t" + d["member"] + "\t" + str(total) + "\n")
    return {"id": iid, "member": d["member"], "lines": lines, "subtotal": sub, "discount": disc, "tax": tax,
            "total": total, "warnings": warnings}
