"""A01-DB-003-H1 のチェック内容。reports.sql を練習データ（SQLite）で動かし、Python で計算した答えと比べる。"""

from helpers import TARGET, load


def run(name):
    q = load("run_sql", TARGET / "tools").queries(TARGET / "reports.sql")
    assert name in q, f"reports.sql に「-- name: {name}」がない"
    db = load("sample_db", TARGET / "tools").connect()
    cur = db.execute(q[name])
    return [c[0] for c in cur.description], cur.fetchall(), db


def filled(db):
    days = [d for (d,) in db.execute("select day from calendar order by day")]
    sales = dict(((s, d), v) for s, d, v in db.execute("select store_id, day, sales from daily_sales"))
    stores = [s for (s,) in db.execute("select id from stores order by id")]
    return days, stores, sales


def near(a, b):
    return (a is None and b is None) or (a is not None and b is not None and abs(a - b) < 0.051)


def test_1_前日比():
    cols, rows, db = run("day_over_day")
    assert cols == ["store_id", "day", "sales", "prev_sales", "diff_pct"], cols
    days, stores, sales = filled(db)
    want = []
    for s in stores:
        for i, d in enumerate(days):
            v = sales.get((s, d), 0)
            p = sales.get((s, days[i - 1]), 0) if i else None
            want.append((s, d, v, p, None if not p else round(100 * (v - p) / p, 1)))
    assert len(rows) == len(want), "店 × カレンダーの日の数だけ行がある（売上のない日は 0）"
    for got, exp in zip(rows, want):
        assert got[:4] == exp[:4] and near(got[4], exp[4]), f"{got} ではなく {exp}"
    r = next(x for x in rows if x[0] == 2 and x[1] == "2026-12-09")
    assert r[3] == 0 and r[4] is None, "前日の売上が 0 なら、前日比は NULL（0 で割らない）"
    r = next(x for x in rows if x[0] == 3 and x[1] == "2026-12-12")
    assert r[3] == 0, "前日（12-11）は記録がない。lag で「前の行」を取ると 12-09 になってしまう"


def test_2_7日の移動平均():
    cols, rows, db = run("moving_avg_7")
    assert cols == ["store_id", "day", "sales", "avg7"], cols
    days, stores, sales = filled(db)
    want = []
    for s in stores:
        series = [sales.get((s, d), 0) for d in days]
        for i, d in enumerate(days):
            win = series[max(0, i - 6):i + 1]
            want.append((s, d, series[i], round(sum(win) / len(win), 1)))
    assert len(rows) == len(want)
    for got, exp in zip(rows, want):
        assert got[:3] == exp[:3] and near(got[3], exp[3]), f"{got} ではなく {exp}（記録のない日は 0 として7日分）"


def test_3_店ごとの上位3つ():
    cols, rows, db = run("top3_products")
    assert cols == ["store_id", "product", "qty", "rn"], cols
    want = []
    for s in (1, 2, 3):
        ps = sorted(db.execute("select product, qty from product_sales where store_id = ?", (s,)), key=lambda x: (-x[1], x[0]))
        want += [(s, p, q, i + 1) for i, (p, q) in enumerate(ps[:3])]
    assert rows == want, f"{rows}\n同じ数なら product の名前の順。ちょうど3つ（rank では同点で4つになることがある）"


def test_4_ABC分析():
    cols, rows, db = run("abc")
    assert cols == ["product", "qty", "cum_pct", "class"], cols
    tot = sorted(db.execute("select product, sum(qty) from product_sales group by product"), key=lambda x: (-x[1], x[0]))
    all_ = sum(q for _, q in tot)
    run_ = 0
    want = []
    for p, q in tot:
        run_ += q
        share = 100 * run_ / all_
        want.append((p, q, round(share, 1), "A" if share <= 70 else "B" if share <= 90 else "C"))
    for got, exp in zip(rows, want):
        assert got[:2] == exp[:2] and near(got[2], exp[2]) and got[3] == exp[3], f"{got} ではなく {exp}"
    assert len(rows) == len(want)
    assert rows[1][2] != rows[2][2], "同じ数の品物も1行ずつ足す（ROWS の枠）。RANGE の既定の枠だと同じ累計になる"


def test_5_上司をたどる():
    cols, rows, db = run("chain")
    assert cols == ["id", "name", "depth", "path"], cols
    staff = {i: (n, m) for i, n, m in db.execute("select id, name, manager_id from staff")}
    want = []
    for i in sorted(staff):
        names, cur = [], i
        while cur is not None:
            names.append(staff[cur][0])
            cur = staff[cur][1]
        want.append((i, staff[i][0], len(names) - 1, " > ".join(reversed(names))))
    assert rows == want, rows
