"""07-06 の実験：表を変える文ごとに、取るロック・表を書き直すか・かかる時間を測る。

    python 07-db/06-migrate/tools/ddl_probe.py           # 1〜2分

orders を写した orders_m（128万行）で試す。文は1つずつトランザクションの中で流し、測ったら取り消す（orders_m は変わらない）。
結果は画面と out/ddl.json に出す。
"""

import json
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from pgsession import Session  # noqa: E402

STATEMENTS = [
    "alter table orders_m add column note text",
    "alter table orders_m add column points int default 0",
    "alter table orders_m add column flag boolean not null default false",
    "alter table orders_m add column created timestamptz default now()",
    "alter table orders_m add column token uuid default gen_random_uuid()",
    "alter table orders_m add column double_total int generated always as (total * 2) stored",
    "alter table orders_m alter column code type varchar(50)",
    "alter table orders_m alter column code type text",
    "alter table orders_m alter column status type varchar(10)",
    "alter table orders_m alter column member_id type bigint",
    "alter table orders_m alter column total set not null",
    "alter table orders_m add constraint total_nn check (total is not null)",
    "alter table orders_m add constraint total_nn check (total is not null) not valid",
    "alter table orders_m validate constraint total_ok",
    "alter table orders_m rename column member_id to customer_id",
    "alter table orders_m rename to orders_x",
    "alter table orders_m drop column status",
    "alter table orders_m alter column total set default 0",
    "alter table orders_m add constraint orders_m_store_fk foreign key (store_id) references stores",
    "alter table orders_m add constraint orders_m_store_fk foreign key (store_id) references stores not valid",
    "create index orders_m_member on orders_m (member_id)",
    "update orders_m set total = total",
]


LOCK_ORDER = ["AccessShareLock", "RowShareLock", "RowExclusiveLock", "ShareUpdateExclusiveLock", "ShareLock",
              "ShareRowExclusiveLock", "ExclusiveLock", "AccessExclusiveLock"]


def one(s, sql):
    r = s.run(sql, timeout=600)
    if r.error:
        raise RuntimeError(f"{r.sqlstate} {r.error}\n{sql}")
    return r.rows[0] if r.rows else None


def setup(s):
    s.run("drop table if exists orders_m")
    one(s, "create table orders_m as select * from orders; alter table orders_m add primary key (id); select 1")
    s.run("alter table orders_m add constraint total_ok check (total >= 0) not valid")
    s.run("alter table orders_m add column code varchar(20)")
    s.run("vacuum analyze orders_m")
    return int(one(s, "select count(*) from orders_m"))


def probe(s, sql):
    s.run("begin")
    oid = one(s, "select 'orders_m'::regclass::oid")       # 名前が変わっても追えるように、番号で見る
    before = one(s, f"select pg_relation_filenode({oid})")
    t0 = time.perf_counter()
    r = s.run(sql, timeout=600)
    sec = time.perf_counter() - t0
    out = {"sql": sql, "sec": round(sec, 3)}
    if r.error:
        out["error"] = f"{r.sqlstate} {r.error}"
    else:
        modes = one(s, "select string_agg(mode, ',') from pg_locks where pid = pg_backend_pid()"
                       f" and relation = {oid}") or ""
        held = [m for m in LOCK_ORDER if m in modes.split(",")]
        out["lock"] = held[-1] if held else None
        out["rewrite"] = one(s, f"select pg_relation_filenode({oid})") != before
    s.run("rollback")
    return out


def concurrently(s, watcher):
    """create index concurrently はトランザクションの中で流せないので、別の接続からロックを見る。"""
    seen = set()
    done = threading.Event()

    def watch():
        while not done.is_set():
            r = watcher.run(f"select string_agg(mode, ',') from pg_locks where pid = {s.pid}"
                            " and relation = 'orders_m'::regclass")
            if r.rows and r.rows[0]:
                seen.update(r.rows[0].split(","))
            time.sleep(0.02)

    th = threading.Thread(target=watch)
    th.start()
    t0 = time.perf_counter()
    s.run("create index concurrently orders_m_member_c on orders_m (member_id)", timeout=600)
    sec = time.perf_counter() - t0
    done.set()
    th.join()
    s.run("drop index orders_m_member_c")
    held = [m for m in LOCK_ORDER if m in seen]
    return {"sql": "create index concurrently orders_m_member_c on orders_m (member_id)", "sec": round(sec, 3),
            "lock": held[-1] if held else None, "rewrite": False}


def lock_queue(a, b, c, timeout=None):
    """A が読んでいる途中に、B が表を変えようとすると、あとから来た C の読みも待たされる。"""
    a.run("begin")
    a.run("select count(*) from orders_m")
    if timeout:
        b.run(f"set lock_timeout = '{timeout}'")
    t0 = time.perf_counter()
    b.send("alter table orders_m add column memo2 text")
    time.sleep(0.2)
    c.send("select total from orders_m where id = 1")
    rc = c.wait(1.5)
    c_waited = rc is None
    rb = b.wait(0.01)
    a.run("rollback")
    if rb is None:
        rb = b.wait(10)
    b_sec = time.perf_counter() - t0
    if rc is None:
        rc = c.wait(10)
    b.run("alter table orders_m drop column if exists memo2")
    if timeout:
        b.run("reset lock_timeout")
    return {"lock_timeout": timeout, "c_blocked_over_1_5s": c_waited, "c_sec": round(rc.seconds, 2),
            "b_error": rb.sqlstate, "b_sec": round(b_sec, 2)}


def main():
    a, b, c = Session("A"), Session("B"), Session("C")
    res = {"version": one(a, "show server_version"),
           "rows": setup(a)}
    print(f"orders_m：{res['rows']:,} 行")
    res["ddl"] = []
    for sql in STATEMENTS:
        r = probe(a, sql)
        res["ddl"].append(r)
        print(f"{r['sec']:8.3f} 秒  {str(r.get('lock')):26} 書き直し={str(r.get('rewrite')):5}  {sql}"
              + (f"  ✗ {r['error']}" if "error" in r else ""))
    a.run("alter table orders_m add constraint total_nn_ok check (total is not null)")
    r = probe(a, "alter table orders_m alter column total set not null")
    r["note"] = "先に total_nn_ok check (total is not null) を確かめ済み"
    res["set_not_null_with_check"] = r
    print(f"{r['sec']:8.3f} 秒  {r['lock']:26} 書き直し=False  {r['sql']}（{r['note']}）")
    a.run("alter table orders_m drop constraint total_nn_ok")
    r = concurrently(a, b)
    res["ddl"].append(r)
    print(f"{r['sec']:8.3f} 秒  {r['lock']:26} 書き直し=False  {r['sql']}")
    res["queue"] = lock_queue(a, b, c)
    print(f"ロックの列（lock_timeout なし）：{res['queue']}")
    res["queue_timeout"] = lock_queue(a, b, c, "200ms")
    print(f"ロックの列（lock_timeout 200ms）：{res['queue_timeout']}")
    out = HERE.parent / "out"
    out.mkdir(exist_ok=True)
    (out / "ddl.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
