"""1,000 件の注文を、やり方を変えて処理し、終わりの形が正しくない注文を数える。
最後に、進め役が途中で落ちる場合を、記録あり・なしで比べる。

    python 16-arch/04-saga/tools/run_saga.py
"""

import json
import random
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
sys.path.insert(0, str(L / "tools"))
import saga  # noqa: E402
from services import Crash, World  # noqa: E402

N, AMOUNT = 1000, 680


def steps_for(w, o, keys=True, crash_at=None):
    def act(name, fn):
        def run(attempt):
            fn()
            if crash_at == name:
                raise Crash()
        return run
    k = (lambda s: f"{o}:{s}") if keys else (lambda s: None)
    return [
        saga.step("注文を作る", act("注文を作る", lambda: w.create(o)), lambda a: w.cancel(o)),
        saga.step("在庫を取り置く", act("在庫を取り置く", lambda: w.reserve(o)), lambda a: w.release(o)),
        saga.step("お金を引く", act("お金を引く", lambda: w.charge(o, AMOUNT, k("charge"))), lambda a: w.refund(o, k("refund"))),
        saga.step("配達を決める", act("配達を決める", lambda: w.schedule(o)), lambda a: w.unschedule(o)),
        saga.step("注文を確定する", act("注文を確定する", lambda: w.confirm(o)), None),
    ]


def naive(w, o):
    """取り消しをしない。失敗したらそこで止める。"""
    for s in steps_for(w, o):
        try:
            s["action"](0)
        except Exception:  # noqa: BLE001
            return


def count(w, label):
    bad = [o for o in range(N) if not w.check(o, AMOUNT)]
    double = sum(1 for o in range(N) if sum(x for x in w.ledger.get(o, []) if x > 0) > AMOUNT)
    charged_no_order = sum(1 for o in range(N) if w.orders.get(o) != "確定" and sum(w.ledger.get(o, [])) > 0)
    done = sum(1 for o in range(N) if w.orders.get(o) == "確定")
    r = {"name": label, "bad": len(bad), "double": double, "charged_no_order": charged_no_order, "done": done}
    print(f"{label:<26} 形が正しくない {r['bad']:>3}・二重に引いた {double:>3}・確定していないのにお金だけ {charged_no_order:>3}・確定 {done}")
    return r


out = {"runs": []}
w = World()
for o in range(N):
    naive(w, o)
out["runs"].append(count(w, "取り消しなし"))

w = World()
stuck = 0
for o in range(N):
    stuck += saga.run_saga(steps_for(w, o, keys=False), comp_retries=1)["status"] == "stuck"
out["runs"].append(count(w, "Saga（key なし・取り消し 1 回）"))
out["runs"][-1]["stuck"] = stuck

w = World()
stuck = 0
for o in range(N):
    stuck += saga.run_saga(steps_for(w, o, keys=True), comp_retries=5)["status"] == "stuck"
out["runs"].append(count(w, "Saga（key あり・取り消し 5 回）"))
out["runs"][-1]["stuck"] = stuck

# 進め役が落ちる：100 件、どこかの手順のあとで落ちる
try:
    import saga_log
except ImportError:
    saga_log = None
names = [s["name"] for s in steps_for(World(), 0)][:4]
for use_log in (False, True):
    if use_log and saga_log is None:
        print("（saga_log.py を作ると、記録ありの場合を試せます）")
        break
    w = World(seed=7)
    rnd = random.Random(1604)
    path = L / "saga.log"
    path.unlink(missing_ok=True)
    for o in range(100):
        crash_at = rnd.choice(names)
        log = saga_log.SagaLog(path, o) if use_log else None
        try:
            saga.run_saga(steps_for(w, o, crash_at=crash_at), log=log)
        except Crash:
            pass
    left = 0
    if use_log:
        left = len(saga_log.unfinished(path))
        saga_log.recover(path, lambda sid: steps_for(w, int(sid)))
    bad = [o for o in range(100) if not w.check(o, AMOUNT)]
    money = sum(1 for o in range(100) if w.orders.get(o) != "確定" and sum(w.ledger.get(o, [])) > 0)
    label = "落ちる・記録あり＋立て直し" if use_log else "落ちる・記録なし"
    print(f"{label:<26} 形が正しくない {len(bad):>3}/100・お金だけ引いた {money:>3}・終わっていなかった Saga {left}")
    out["crash_" + ("log" if use_log else "nolog")] = {"bad": len(bad), "money": money, "unfinished": left}
    path.unlink(missing_ok=True)
(L / "out").mkdir(exist_ok=True)
(L / "out" / "saga.json").write_text(json.dumps(out, ensure_ascii=False))
