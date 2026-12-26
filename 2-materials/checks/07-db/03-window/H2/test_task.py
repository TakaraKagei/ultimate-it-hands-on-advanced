"""A01-DB-003-H2 のチェック内容。自分の window() を SQLite のウィンドウ関数と比べる。"""

import random
import sqlite3

from helpers import load


def data(seed=5, n=60):
    rng = random.Random(seed)
    rows = [{"id": i, "g": rng.choice("abc"), "k": rng.randint(1, 6), "v": rng.choice([None, *range(10)])}
            for i in range(n)]
    db = sqlite3.connect(":memory:")
    db.execute("create table t (id, g, k, v)")
    db.executemany("insert into t values (?, ?, ?, ?)", [(r["id"], r["g"], r["k"], r["v"]) for r in rows])
    return rows, db


def same(mine, ref):
    assert len(mine) == len(ref)
    for i, (a, b) in enumerate(zip(mine, ref)):
        assert (a is None and b is None) or (a is not None and b is not None and abs(a - b) < 1e-9), \
            f"id={i}：{a} ではなく {b}"


def check(func, expr, **kw):
    w = load("window")
    for seed in (5, 6):
        rows, db = data(seed)
        ref = [x[1] for x in db.execute(f"select id, {expr} from t order by id")]
        same(w.window(rows, func, **kw), ref)


def test_1_番号と順位():
    check("row_number", "row_number() over (partition by g order by k, id)",
          partition_by=["g"], order_by=[("k", False), ("id", False)])
    check("rank", "rank() over (partition by g order by k desc)", partition_by=["g"], order_by=[("k", True)])
    check("dense_rank", "dense_rank() over (order by k)", order_by=[("k", False)])
    check("rank", "rank() over (order by g, k desc)", order_by=[("g", False), ("k", True)])


def test_2_前の行():
    check("lag", "lag(v) over (partition by g order by id)", arg="v", partition_by=["g"], order_by=[("id", False)])
    check("lag", "lag(k, 2, -1) over (order by id)", arg="k", order_by=[("id", False)], offset=2, default=-1)


def test_3_既定の枠():
    check("sum", "sum(v) over (partition by g order by k)", arg="v", partition_by=["g"], order_by=[("k", False)])
    check("avg", "avg(v) over (partition by g)", arg="v", partition_by=["g"])
    check("count", "count(v) over ()", arg="v")
    check("last_value", "last_value(v) over (partition by g order by k, id)", arg="v",
          partition_by=["g"], order_by=[("k", False), ("id", False)])


def test_4_行の枠():
    check("sum", "sum(v) over (partition by g order by id rows between 2 preceding and current row)", arg="v",
          partition_by=["g"], order_by=[("id", False)], frame=("rows", -2, 0))
    check("count", "count(v) over (order by id rows between 1 preceding and 1 following)", arg="v",
          order_by=[("id", False)], frame=("rows", -1, 1))
    check("first_value", "first_value(v) over (partition by g order by id rows between 1 following and unbounded following)",
          arg="v", partition_by=["g"], order_by=[("id", False)], frame=("rows", 1, None))
    check("sum", "sum(k) over (order by id rows between unbounded preceding and 3 preceding)", arg="k",
          order_by=[("id", False)], frame=("rows", None, -3))


def test_5_知らない関数():
    w = load("window")
    try:
        w.window([{"a": 1}], "median", arg="a")
        raise AssertionError("知らない関数の名前は ValueError")
    except ValueError:
        pass
