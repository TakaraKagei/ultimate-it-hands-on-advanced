"""07-06 の実験：新しい列 customer_id に、member_id の値を書き移す。一度に全部と、あなたの backfill.py で少しずつを比べる。

    python 07-db/06-migrate/tools/backfill_pg.py           # 1分ほど

そのあいだ、別の接続が1行ずつ注文を更新し続け、どれだけ待たされたかを測る。結果は画面と out/backfill.json に出す。
"""

import json
import random
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE.parent))
from pgsession import Session  # noqa: E402

DUAL_WRITE = """
create or replace function orders_m_dual() returns trigger language plpgsql as $$
begin
  new.customer_id := new.member_id;
  return new;
end $$;
create trigger orders_m_dual before insert or update of member_id on orders_m
  for each row execute function orders_m_dual();
"""


def one(s, sql):
    r = s.run(sql, timeout=900)
    if r.error:
        raise RuntimeError(f"{r.sqlstate} {r.error}\n{sql}")
    return r.rows[0] if r.rows else None


def prepare(s):
    s.run("drop table if exists orders_m")
    s.run("create table orders_m as select * from orders")
    s.run("alter table orders_m add primary key (id)")
    s.run("alter table orders_m add column customer_id bigint")
    s.run(DUAL_WRITE)
    s.run("vacuum analyze orders_m")


class Writer:
    """お店の注文の更新：0.02 秒ごとに、ランダムな1行を更新し、かかった時間を記録する。"""

    def __init__(self, hi):
        self.s = Session("W")
        self.hi = hi
        self.waits = []
        self.stop = threading.Event()
        self.th = threading.Thread(target=self.loop)

    def loop(self):
        rng = random.Random(1)
        while not self.stop.is_set():
            r = self.s.run(f"update orders_m set total = total where id = {rng.randint(1, self.hi)}", timeout=600)
            self.waits.append(r.seconds)
            time.sleep(0.02)

    def __enter__(self):
        self.th.start()
        return self

    def __exit__(self, *exc):
        self.stop.set()
        self.th.join()
        self.s.close()

    def summary(self):
        w = sorted(self.waits)
        return {"updates": len(w), "max_sec": round(w[-1], 3), "p99_sec": round(w[int(len(w) * 0.99) - 1], 3)}


def wal_mb(s, start):
    return round(int(one(s, f"select pg_current_wal_lsn() - '{start}'::pg_lsn")) / 1024 / 1024, 1)


def single(s, hi):
    prepare(s)
    lsn = one(s, "select pg_current_wal_lsn()")
    with Writer(hi) as w:
        time.sleep(0.3)
        t0 = time.perf_counter()
        s.run("update orders_m set customer_id = member_id where customer_id is distinct from member_id", timeout=900)
        sec = time.perf_counter() - t0
        time.sleep(0.3)
    return {"sec": round(sec, 2), "writer": w.summary(), "wal_mb": wal_mb(s, lsn)}


def batched(s, hi, bf, size, target):
    prepare(s)
    todo = int(one(s, "select count(*) from orders_m where customer_id is distinct from member_id"))
    lsn = one(s, "select pg_current_wal_lsn()")
    first = []

    def execute(a, b):
        r = s.run(f"with u as (update orders_m set customer_id = member_id where id >= {a} and id < {b}"
                  f" and customer_id is distinct from member_id returning 1) select count(*) from u", timeout=600)
        if r.error:
            raise RuntimeError(r.error)
        return int(r.rows[0])

    def on_batch(a, b, n, sec):
        if len(first) < 5:
            first.append((b - a, sec, n))

    with Writer(hi) as w:
        time.sleep(0.3)
        rep = bf.run(execute, 1, hi, size, target=target, on_batch=on_batch)
        time.sleep(0.3)
    t5 = sum(t for _, t, _ in first)
    est_ids = bf.eta(sum(k for k, _, _ in first), hi, t5) + t5           # id の範囲で見積もる
    est_rows = bf.eta(sum(n for _, _, n in first), todo, t5) + t5        # 書き移す行の数で見積もる
    left = one(s, "select count(*) from orders_m where customer_id is distinct from member_id")
    return {"size": size, "target": target, "batches": rep.batches, "rows": rep.rows, "sec": round(rep.seconds, 2),
            "slowest_sec": round(rep.slowest, 3), "todo_rows": todo, "estimate_by_ids_sec": round(est_ids, 2),
            "estimate_by_rows_sec": round(est_rows, 2), "writer": w.summary(),
            "wal_mb": wal_mb(s, lsn), "left": int(left), "sizes_head": rep.sizes[:6]}


def main():
    s = Session("M")
    hi = int(one(s, "select max(id) from orders"))
    res = {"rows": int(one(s, "select count(*) from orders")), "max_id": hi, "single": single(s, hi)}
    print(f"一度に全部：{res['single']}")
    try:
        import backfill as bf
    except ImportError:
        print("backfill.py がまだないので、少しずつの実験は飛ばします")
        bf = None
    if bf:
        for size, target in [(20_000, None), (2_000, 0.05)]:
            key = f"batched_{size}" + ("_adaptive" if target else "")
            res[key] = batched(s, hi, bf, size, target)
            print(f"少しずつ（{key}）：{res[key]}")
    s.run("insert into orders_m (id, store_id, member_id, ordered_at, total, status)"
          " values (9999999, 1, 42, now(), 100, 'paid')")
    res["dual_write_new_row"] = one(s, "select customer_id from orders_m where id = 9999999")
    out = HERE.parent / "out"
    out.mkdir(exist_ok=True)
    (out / "backfill.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
