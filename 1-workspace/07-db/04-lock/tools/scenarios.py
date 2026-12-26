"""07-04 の実験：2つ以上の接続で、なくなる更新・ロックの待ち・デッドロック・書きこみのゆがみを再現する。

    python 07-db/04-lock/tools/scenarios.py          # 30秒ほど

あなたの serial.py（retry と Retryable）があれば、同時に数を増やす実験でそれを使う。結果は out/locks.json にも書く。
"""

import json
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE.parent))
from pgsession import Session  # noqa: E402

SETUP = """
drop table if exists item, shift, counter;
create table item (id int primary key, name text, stock int not null);
insert into item values (1, 'クリスマスケーキ', 5), (2, 'シュトーレン', 5);
create table shift (staff text primary key, on_duty boolean not null);
insert into shift values ('山田', true), ('佐藤', true);
create table counter (id int primary key, n int not null);
insert into counter values (1, 0);
"""


def stock(s, id_=1):
    return int(s.run(f"select stock from item where id = {id_}").rows[0])


def lost_update(a, b):
    """アプリが「読んで、計算して、書く」。2人が同時に1個ずつ売る（READ COMMITTED）。"""
    a.run(SETUP)
    a.run("begin"); b.run("begin")
    sa = int(a.run("select stock from item where id = 1").rows[0])
    sb = int(b.run("select stock from item where id = 1").rows[0])
    a.run(f"update item set stock = {sa - 1} where id = 1")
    b.send(f"update item set stock = {sb - 1} where id = 1")
    blocked = b.wait(0.3) is None
    a.run("commit")
    b.wait(5)
    b.run("commit")
    return {"read_by_both": [sa, sb], "b_blocked_until_a_commit": blocked, "final": stock(a), "expected": 3}


def atomic_update(a, b):
    a.run(SETUP)
    a.run("begin"); b.run("begin")
    a.run("update item set stock = stock - 1 where id = 1")
    b.send("update item set stock = stock - 1 where id = 1")
    blocked = b.wait(0.3) is None
    a.run("commit")
    b.wait(5)
    b.run("commit")
    return {"b_blocked_until_a_commit": blocked, "final": stock(a), "expected": 3}


def for_update(a, b, hold=0.5):
    a.run(SETUP)
    a.run("begin"); b.run("begin")
    a.run("select stock from item where id = 1 for update")
    b.send("select stock from item where id = 1 for update")
    time.sleep(0.1)
    who = a.run(f"select wait_event_type, wait_event, pg_blocking_pids(pid) = array[{a.pid}]"
                f" from pg_stat_activity where pid = {b.pid}").rows[0].split("\t")
    time.sleep(hold - 0.1)
    a.run("update item set stock = stock - 1 where id = 1")
    a.run("commit")
    r = b.wait(5)
    b.run("update item set stock = stock - 1 where id = 1")
    b.run("commit")
    return {"b_waited_sec": round(r.seconds, 2), "b_saw_stock": int(r.rows[0]), "wait_event": who[:2],
            "blocked_by_a": who[2] == "t", "final": stock(a)}


def deadlock(a, b, ordered=False):
    a.run(SETUP)
    a.run("begin"); b.run("begin")
    first_b, second_b = (1, 2) if ordered else (2, 1)
    a.run("update item set stock = stock - 1 where id = 1")
    b.send(f"update item set stock = stock - 1 where id = {first_b}")
    rb1 = b.wait(0.2)
    a.send("update item set stock = stock - 1 where id = 2")
    time.sleep(0.2)
    if rb1 is None:                      # 順番をそろえたので、b は a を待っている
        a.wait(5); a.run("commit")
        b.wait(5)
        b.run(f"update item set stock = stock - 1 where id = {second_b}")
        b.run("commit")
        return {"errors": [], "final": [stock(a, 1), stock(a, 2)]}
    b.send(f"update item set stock = stock - 1 where id = {second_b}")
    ra, rb = a.wait(5), b.wait(5)
    errs = [(n, r.sqlstate, r.error, round(r.seconds, 2)) for n, r in (("A", ra), ("B", rb)) if r.error]
    a.run("commit"); b.run("commit")
    return {"errors": errs, "final": [stock(a, 1), stock(a, 2)]}


def write_skew(a, b, level):
    """当番は少なくとも1人。2人が同時に「もう1人いるから」と休みにする。"""
    a.run(SETUP)
    a.run(f"begin isolation level {level}"); b.run(f"begin isolation level {level}")
    na = int(a.run("select count(*) from shift where on_duty").rows[0])
    nb = int(b.run("select count(*) from shift where on_duty").rows[0])
    if na >= 2:
        a.run("update shift set on_duty = false where staff = '山田'")
    if nb >= 2:
        b.run("update shift set on_duty = false where staff = '佐藤'")
    ca = a.run("commit")
    cb = b.run("commit")
    left = int(a.run("select count(*) from shift where on_duty").rows[0])
    return {"seen": [na, nb], "commit_errors": [(r.sqlstate, r.error) for r in (ca, cb) if r.error], "on_duty_after": left}


def lock_timeout(a, b):
    a.run(SETUP)
    a.run("begin")
    a.run("update item set stock = stock - 1 where id = 1")
    r = b.run("set lock_timeout = '200ms'; update item set stock = stock - 1 where id = 1")
    a.run("rollback")
    b.run("reset lock_timeout")
    return {"sqlstate": r.sqlstate, "error": r.error, "sec": round(r.seconds, 2)}


def counter_race(workers=4, each=50):
    """何人かで同時に数を1ずつ増やす。3つの書き方を比べる。"""
    try:
        import serial
    except ImportError:
        serial = None
    res = {}
    for how in ("read_then_write", "atomic", "serializable_retry"):
        if how == "serializable_retry" and serial is None:
            continue
        ss = [Session(f"W{i}") for i in range(workers)]
        ss[0].run(SETUP)
        retries = [0] * workers
        failures = [0] * workers

        def work(i):
            s = ss[i]
            for _ in range(each):
                if how == "atomic":
                    s.run("update counter set n = n + 1 where id = 1")
                elif how == "read_then_write":
                    s.run("begin")
                    n = int(s.run("select n from counter where id = 1").rows[0])
                    s.run(f"update counter set n = {n + 1} where id = 1")
                    s.run("commit")
                else:
                    def once():
                        s.run("begin isolation level serializable")
                        r = s.run("select n from counter where id = 1")
                        u = s.run(f"update counter set n = {int(r.rows[0]) + 1} where id = 1") if not r.error else r
                        c = s.run("commit") if not u.error else (s.run("rollback"), u)[1]
                        if u.error or c.error:
                            failures[i] += 1
                            raise serial.Retryable((u.error or c.error))
                    _, k = serial.retry(once, tries=50, base=0.002, cap=0.05)
                    retries[i] += k

        t0 = time.perf_counter()
        th = [threading.Thread(target=work, args=(i,)) for i in range(workers)]
        for t in th:
            t.start()
        for t in th:
            t.join()
        sec = time.perf_counter() - t0
        n = int(ss[0].run("select n from counter where id = 1").rows[0])
        res[how] = {"final": n, "expected": workers * each, "sec": round(sec, 2), "retries": sum(retries)}
        for s in ss:
            s.close()
    return res


def main():
    a, b = Session("A"), Session("B")
    res = {}
    steps = [("なくなる更新（読んで計算して書く）", "lost_update", lambda: lost_update(a, b)),
             ("1文で減らす", "atomic_update", lambda: atomic_update(a, b)),
             ("SELECT … FOR UPDATE", "for_update", lambda: for_update(a, b)),
             ("デッドロック（逆の順でロック）", "deadlock", lambda: deadlock(a, b)),
             ("同じ順でロック", "deadlock_ordered", lambda: deadlock(a, b, ordered=True)),
             ("当番（REPEATABLE READ）", "skew_repeatable_read", lambda: write_skew(a, b, "repeatable read")),
             ("当番（SERIALIZABLE）", "skew_serializable", lambda: write_skew(a, b, "serializable")),
             ("待つのは 200ms まで", "lock_timeout", lambda: lock_timeout(a, b))]
    for title, key, fn in steps:
        res[key] = fn()
        print(f"{title}：{res[key]}")
    a.close(); b.close()
    res["counter"] = counter_race()
    for k, v in res["counter"].items():
        print(f"同時に数を増やす（{k}）：{v}")
    out = HERE.parent / "out"
    out.mkdir(exist_ok=True)
    (out / "locks.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
