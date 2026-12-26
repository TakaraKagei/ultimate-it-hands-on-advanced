"""PostgreSQL の本物の B木を見る：主キーの種類（連番・UUID v4・UUID v7）と、更新で増える索引。

    python 07-db/02-btree/tools/pg_keys.py        # 1分ほど

pageinspect と pgstattuple（PostgreSQL に付いてくる拡張）を使う。結果は out/pg_keys.json にも書く。
"""

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from pg import sql, start  # noqa: E402

N = 1_000_000


def stats(index):
    level, size, leaves, density = sql(
        f"select tree_level, index_size, leaf_pages, avg_leaf_density from pgstatindex('{index}')").split("\t")
    return {"levels": int(level) + 1, "mb": round(int(size) / 2**20, 1), "leaf_pages": int(leaves),
            "leaf_density": float(density)}


def main():
    start()
    sql("create extension if not exists pageinspect; create extension if not exists pgstattuple")
    res = {"keys": {}}
    print(f"主キーの種類ごとに {N:,} 行を入れる")
    for kind, typ, expr in [("連番 bigint", "bigint", "i"), ("UUID v4", "uuid", "gen_random_uuid()"),
                            ("UUID v7", "uuid", "uuidv7()")]:
        sql(f"drop table if exists bt_keys; create table bt_keys (id {typ} primary key, v int)")
        t = time.perf_counter()
        sql(f"insert into bt_keys select {expr}, i from generate_series(1, {N}) i")
        row = {"insert_sec": round(time.perf_counter() - t, 2), **stats("bt_keys_pkey")}
        res["keys"][kind] = row
        print(f"  {kind:<12} {row['insert_sec']:>5} 秒  段 {row['levels']}  {row['mb']:>5} MB"
              f"  葉 {row['leaf_pages']:>5} ページ  詰まり {row['leaf_density']}%")
    sql("drop table bt_keys")
    one = sql("select live_items, page_size from bt_page_stats('orders_pkey', 1)").split("\t") \
        if sql("select to_regclass('orders_pkey') is not null") == "t" else None
    if one:
        res["orders_pkey_one_leaf"] = {"items": int(one[0]), "page_size": int(one[1])}

    print("全部の行を1回ずつ更新すると、主キーの索引はどうなるか（索引のない列 v を更新）")
    sql(f"drop table if exists bt_upd; create table bt_upd (id bigint primary key, v int, pad text);"
        f"insert into bt_upd select i, 0, repeat('x', 80) from generate_series(1, {N // 2}) i; vacuum analyze bt_upd")
    steps = {"入れた直後": stats("bt_upd_pkey")}
    sql("update bt_upd set v = 1")
    steps["全部を更新"] = stats("bt_upd_pkey")
    sql("vacuum bt_upd")
    steps["VACUUM"] = stats("bt_upd_pkey")
    sql("reindex index bt_upd_pkey")
    steps["REINDEX"] = stats("bt_upd_pkey")
    sql("drop table bt_upd")
    res["update"] = steps
    for k, v in steps.items():
        print(f"  {k:<8} {v['mb']:>5} MB  葉 {v['leaf_pages']:>5} ページ  詰まり {v['leaf_density']}%")
    out = HERE.parent / "out"
    out.mkdir(exist_ok=True)
    (out / "pg_keys.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
