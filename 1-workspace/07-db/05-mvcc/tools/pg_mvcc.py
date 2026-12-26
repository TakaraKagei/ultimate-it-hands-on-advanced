"""07-05 の実験：PostgreSQL の行の版（xmin・xmax）と、VACUUM が消せない版を確かめる。

    python 07-db/05-mvcc/tools/pg_mvcc.py        # 1分ほど

結果は画面と out/mvcc.json に出す。
"""

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from pgsession import Session  # noqa: E402


def rows(s, sql):
    r = s.run(sql, timeout=600)
    if r.error:
        raise RuntimeError(f"{r.sqlstate} {r.error}\n{sql}")
    return [line.split("\t") for line in r.rows]


def one(s, sql):
    return rows(s, sql)[0][0]


def page_items(s, table):
    return [{"lp": int(lp), "xmin": int(xmin), "xmax": int(xmax), "ctid": ctid}
            for lp, xmin, xmax, ctid in rows(s, f"select lp, t_xmin, t_xmax, t_ctid from heap_page_items(get_raw_page('{table}', 0))"
                                                f" where t_xmin is not null order by lp")]


def versions(a, b):
    a.run("create extension if not exists pageinspect; create extension if not exists pgstattuple")
    a.run("drop table if exists acct; create table acct (id int primary key, owner text, balance int);"
          "insert into acct values (1, '本店', 1000)")
    res = {"after_insert": rows(a, "select xmin, xmax, ctid, balance from acct")[0]}
    a.run("begin isolation level repeatable read")
    res["a_snapshot"] = one(a, "select pg_current_snapshot()")
    res["a_reads"] = one(a, "select balance from acct where id = 1")
    b.run("begin")
    res["b_xid"] = one(b, "select pg_current_xact_id()")
    b.run("update acct set balance = 1200 where id = 1")
    c = Session("C")
    c.run("insert into acct values (2, '駅前店', 500)")          # B より後に始まり、先に終わる
    res["c_xid_committed"] = one(c, "select xmin from acct where id = 2")
    res["snapshot_while_b_active"] = one(c, "select pg_current_snapshot()")
    c.close()
    b.run("commit")
    res["a_sees_rows"] = rows(a, "select id, balance from acct order by id")
    res["a_reads_after_b_commit"] = one(a, "select balance from acct where id = 1")
    res["new_session_reads"] = one(b, "select balance from acct where id = 1")
    res["page"] = page_items(b, "acct")
    a.run("commit")
    return res


def update_conflict(a, b, level):
    a.run("drop table if exists acct2; create table acct2 (id int primary key, balance int); insert into acct2 values (1, 1000)")
    a.run(f"begin isolation level {level}")
    a.run("select balance from acct2 where id = 1")
    b.run("update acct2 set balance = balance + 200 where id = 1")
    r = a.run("update acct2 set balance = balance - 100 where id = 1")
    a.run("commit" if not r.error else "rollback")
    return {"sqlstate": r.sqlstate, "error": r.error, "final": one(b, "select balance from acct2 where id = 1")}


def stat(s, table):
    sz = int(one(s, f"select pg_relation_size('{table}')"))
    live, dead = rows(s, f"select tuple_count, dead_tuple_count from pgstattuple('{table}')")[0]
    return {"mb": round(sz / 1024 / 1024, 1), "live": int(live), "dead": int(dead)}


def horizon(a, b, n=200_000):
    b.run(f"drop table if exists t; create table t (id int primary key, v int) with (autovacuum_enabled = off);"
          f"insert into t select g, 0 from generate_series(1, {n}) g; vacuum t")
    res = {"start": stat(b, "t")}
    a.run("begin isolation level repeatable read")
    a.run("select count(*) from t")
    res["a_xmin_held"] = one(b, f"select backend_xmin from pg_stat_activity where pid = {a.pid}")
    b.run("update t set v = v + 1")
    res["after_update"] = stat(b, "t")
    b.run("vacuum t")
    res["vacuum_while_a_open"] = stat(b, "t")
    res["a_still_sees"] = one(a, "select sum(v) from t")
    a.run("commit")
    b.run("vacuum t")
    res["vacuum_after_a_commit"] = stat(b, "t")
    b.run("update t set v = v + 1")
    res["update_reuses_space"] = stat(b, "t")
    return res


def growth(b, n=200_000, rounds=5):
    out = {}
    for mode in ("no_vacuum", "vacuum_each", "vacuum_full_end"):
        b.run(f"drop table if exists g; create table g (id int primary key, v int, pad text) with (autovacuum_enabled = off);"
              f"insert into g select x, 0, repeat('x', 50) from generate_series(1, {n}) x; vacuum g")
        sizes = [stat(b, "g")["mb"]]
        for _ in range(rounds):
            b.run("update g set v = v + 1")
            if mode == "vacuum_each":
                b.run("vacuum g")
            sizes.append(stat(b, "g")["mb"])
        if mode == "vacuum_full_end":
            t0 = time.perf_counter()
            b.run("vacuum full g")
            out["vacuum_full_sec"] = round(time.perf_counter() - t0, 2)
            sizes.append(stat(b, "g")["mb"])
        out[mode] = sizes
    return out


def vacuum_full_blocks(a, b):
    a.run("begin; select count(*) from g")
    b.send("vacuum full g")
    blocked = b.wait(1.0) is None
    lock = one(Session("C"), "select string_agg(mode || ':' || granted, ',') from pg_locks l join pg_class c on c.oid = l.relation"
                             " where c.relname = 'g'")
    a.run("commit")
    b.wait(60)
    return {"vacuum_full_waits_for_reader": blocked, "locks": lock}


def hot(b, n=100_000):
    """索引のない列（memo）と、索引のある列（code）を更新して、HOT 更新になるかを見る。"""
    res = {}
    for ff, col in [(100, "memo"), (50, "memo"), (50, "code")]:
        b.run(f"drop table if exists h; create table h (id int primary key, code int, memo text)"
              f" with (fillfactor = {ff}, autovacuum_enabled = off); create index h_code on h (code);"
              f"insert into h select g, g, 'a' from generate_series(1, {n}) g; vacuum h")
        before = rows(b, "select pg_relation_size('h') / 1024, pg_relation_size('h_code') / 1024")[0]
        b.run("update h set memo = 'b'" if col == "memo" else "update h set code = code + 1")
        b.run("select pg_stat_force_next_flush()")
        time.sleep(0.7)
        upd, hot_, tkb, ikb = rows(b, "select n_tup_upd, n_tup_hot_upd, pg_relation_size('h') / 1024,"
                                      " pg_relation_size('h_code') / 1024 from pg_stat_user_tables where relname = 'h'")[0]
        res[f"ff{ff}_{col}"] = {"updated": int(upd), "hot": int(hot_), "table_kb": [int(before[0]), int(tkb)],
                                "index_code_kb": [int(before[1]), int(ikb)]}
    return res


def main():
    a, b = Session("A"), Session("B")
    res = {"version": one(a, "show server_version")}
    steps = [("行の版", "versions", lambda: versions(a, b)),
             ("同じ行の更新（REPEATABLE READ）", "conflict_rr", lambda: update_conflict(a, b, "repeatable read")),
             ("同じ行の更新（READ COMMITTED）", "conflict_rc", lambda: update_conflict(a, b, "read committed")),
             ("長いトランザクションと VACUUM", "horizon", lambda: horizon(a, b)),
             ("更新のたびに表が育つ", "growth", lambda: growth(b)),
             ("VACUUM FULL は読む人を待つ", "vacuum_full", lambda: vacuum_full_blocks(a, b)),
             ("HOT 更新", "hot", lambda: hot(b))]
    for title, key, fn in steps:
        res[key] = fn()
        print(f"{title}：{json.dumps(res[key], ensure_ascii=False)}")
    out = HERE.parent / "out"
    out.mkdir(exist_ok=True)
    (out / "mvcc.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
