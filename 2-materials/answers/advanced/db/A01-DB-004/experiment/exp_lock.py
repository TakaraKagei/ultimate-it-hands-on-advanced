"""ホストで動かす：07-04 の実験（scenarios.py）と、山田さんの対策の確かめを行い、lock.json に書く。"""

import json
import shutil
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
WS = ROOT / "1-workspace" / "07-db"
sys.path.insert(0, str(WS))
sys.path.insert(0, str(WS / "04-lock" / "tools"))
target = WS / "04-lock" / "serial.py"
had = target.exists()
if not had:
    shutil.copy(HERE.parent / "serial.py", target)
try:
    import scenarios
    scenarios.main()
finally:
    if not had:
        target.unlink()
res = json.loads((WS / "04-lock" / "out" / "locks.json").read_text())
from pgsession import Session  # noqa: E402

res["version"] = Session().run("show server_version").rows[0]
res["deadlock_timeout"] = Session().run("show deadlock_timeout").rows[0]


def orders(n, how, call=0.2):
    """n 人が同時に1個ずつ予約する。外のサービスの呼び出し（call 秒）をトランザクションの中でするか外でするか。"""
    ss = [Session(f"O{i}") for i in range(n)]
    ss[0].run(scenarios.SETUP + "update item set stock = 100 where id = 1;")
    ends = []

    def work(s):
        if how == "inside_for_update":
            s.run("begin")
            s.run("select stock from item where id = 1 for update")
            time.sleep(call)
            s.run("update item set stock = stock - 1 where id = 1")
            s.run("commit")
        elif how == "inside_lock_table":
            s.run("begin")
            s.run("lock table item in exclusive mode")
            s.run("select stock from item where id = 1")
            time.sleep(call)
            s.run("update item set stock = stock - 1 where id = 1")
            s.run("commit")
        else:
            time.sleep(call)
            s.run("update item set stock = stock - 1 where id = 1 and stock >= 1 returning stock")
        ends.append(time.perf_counter())

    t0 = time.perf_counter()
    th = [threading.Thread(target=work, args=(s,)) for s in ss]
    for t in th:
        t.start()
    for t in th:
        t.join()
    out = {"wall_sec": round(time.perf_counter() - t0, 2), "slowest_sec": round(max(ends) - t0, 2),
           "final": int(ss[0].run("select stock from item where id = 1").rows[0])}
    for s in ss:
        s.close()
    return out


res["ten_orders"] = {h: orders(10, h) for h in ("inside_for_update", "inside_lock_table", "outside")}

# LOCK TABLE ... EXCLUSIVE のあいだ、別の店の商品の在庫も変えられない
a, b = Session("A"), Session("B")
a.run(scenarios.SETUP)
a.run("begin; lock table item in exclusive mode")
r_read = b.run("select stock from item where id = 2")
b.send("update item set stock = stock - 1 where id = 2")
blocked = b.wait(0.5) is None
a.run("commit")
b.wait(5)
res["lock_table_other_item"] = {"plain_select_ok": not r_read.error, "update_other_item_blocked": blocked}

# 在庫が負にならない決まり（CHECK）
a.run(scenarios.SETUP + "alter table item add constraint stock_not_negative check (stock >= 0);")
r = a.run("update item set stock = stock - 6 where id = 1")
res["check_constraint"] = {"sqlstate": r.sqlstate, "error": r.error}
r = a.run("update item set stock = stock - 6 where id = 1 and stock >= 6 returning stock")
res["conditional_update_rows"] = len(r.rows)
a.close(); b.close()

(HERE / "lock.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
print(json.dumps({k: res[k] for k in ("ten_orders", "lock_table_other_item", "check_constraint", "conditional_update_rows",
                                      "deadlock_timeout")}, ensure_ascii=False, indent=1))
