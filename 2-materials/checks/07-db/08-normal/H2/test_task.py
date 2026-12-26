"""A01-DB-008-H2 のチェック内容。足し引きで保った集計が、作り直した集計といつも同じになるかを、ランダムな変更で確かめる。"""

import random

from helpers import load

STORES = {1: {"region": "関東"}, 2: {"region": "関東"}, 3: {"region": "中部"}, 4: {"region": "関西"}}
PRODUCTS = {101: {"category": "コーヒー"}, 102: {"category": "コーヒー"}, 201: {"category": "お茶"},
            301: {"category": "ケーキ"}, 302: {"category": "ケーキ"}}


def world(seed):
    rng = random.Random(seed)
    orders = {o: {"ordered_at": f"2026-{rng.randint(1, 3):02d}-{rng.randint(1, 28):02d}", "store_id": rng.choice(list(STORES))}
              for o in range(1, 31)}
    return rng, orders


def test_1_足す():
    r = load("rollup")
    _, orders = world(1)
    orders[1] = {"ordered_at": "2026-02-10", "store_id": 3}
    ru = r.Rollup(orders, PRODUCTS, STORES)
    ru.add({"order_id": 1, "line": 1, "product_id": 301, "qty": 2, "price": 520})
    ru.add({"order_id": 1, "line": 2, "product_id": 302, "qty": 1, "price": 580})
    assert ru.snapshot() == {("2026-02", "中部", "ケーキ"): {"amount": 1620, "qty": 3}}
    try:
        ru.add({"order_id": 1, "line": 1, "product_id": 101, "qty": 1, "price": 1})
        raise AssertionError("同じ明細を2回足せてしまう")
    except ValueError:
        pass
    ru.remove(1, 1)
    ru.remove(1, 2)
    assert ru.snapshot() == {}, "0 になったグループは消す"


def test_2_写して持つ():
    r = load("rollup")
    _, orders = world(2)
    prods = {k: dict(v) for k, v in PRODUCTS.items()}
    ru = r.Rollup(orders, prods, STORES)
    ru.add({"order_id": 3, "line": 1, "product_id": 201, "qty": 1, "price": 500})
    ru.recategorize(201, "ドリンク")
    assert prods[201]["category"] == "お茶", "渡した辞書は変えない"
    assert [k[2] for k in ru.snapshot()] == ["ドリンク"]
    snap = ru.snapshot()
    snap.clear()
    assert ru.snapshot(), "snapshot は写しを返す"


def test_3_作り直しと同じ():
    r = load("rollup")
    for seed in range(5):
        rng, orders = world(seed)
        prods = {k: dict(v) for k, v in PRODUCTS.items()}
        ru = r.Rollup(orders, prods, STORES)
        lines = {}
        for step in range(400):
            op = rng.random()
            if op < 0.45 or not lines:
                k = (rng.randint(1, 30), step)
                ln = {"order_id": k[0], "line": k[1], "product_id": rng.choice(list(PRODUCTS)), "qty": rng.randint(1, 4),
                      "price": rng.choice([450, 500, 520])}
                lines[k] = ln
                ru.add(dict(ln))
            elif op < 0.65:
                k = rng.choice(sorted(lines))
                del lines[k]
                ru.remove(*k)
            elif op < 0.8:
                k = rng.choice(sorted(lines))
                lines[k]["qty"] = rng.randint(1, 4)
                ru.change_qty(*k, lines[k]["qty"])
            elif op < 0.9:
                p, c = rng.choice(list(PRODUCTS)), rng.choice(["コーヒー", "お茶", "ケーキ", "季節"])
                prods[p]["category"] = c
                ru.recategorize(p, c)
            else:
                o, s = rng.randint(1, 30), rng.choice(list(STORES))
                orders[o]["store_id"] = s
                ru.move_order(o, s)
            if step % 50 == 49:
                full = r.rebuild(list(lines.values()), orders, prods, STORES)
                assert r.drift(ru.snapshot(), full) == [], (seed, step)


def test_4_ずれを見つける():
    r = load("rollup")
    a = {("2026-01", "関東", "お茶"): {"amount": 500, "qty": 1}, ("2026-01", "関西", "お茶"): {"amount": 900, "qty": 2}}
    b = {("2026-01", "関東", "お茶"): {"amount": 500, "qty": 1}, ("2026-01", "関西", "お茶"): {"amount": 950, "qty": 2},
         ("2026-02", "関東", "ケーキ"): {"amount": 520, "qty": 1}}
    assert r.drift(a, b) == [("2026-01", "関西", "お茶"), ("2026-02", "関東", "ケーキ")]
    assert r.drift(a, a) == []


def test_5_写しを直し忘れると():
    r = load("rollup")
    _, orders = world(7)
    lines = [{"order_id": o, "line": 1, "product_id": 201, "qty": 1, "price": 500} for o in range(1, 11)]
    ru = r.Rollup(orders, PRODUCTS, STORES)
    for ln in lines:
        ru.add(ln)
    stale = ru.snapshot()
    ru.recategorize(201, "ドリンク")
    prods = {**PRODUCTS, 201: {"category": "ドリンク"}}
    assert r.drift(ru.snapshot(), r.rebuild(lines, orders, prods, STORES)) == []
    assert len(r.drift(stale, ru.snapshot())) == len(stale) * 2, "古い分類のグループが消え、新しい分類のグループができる"
