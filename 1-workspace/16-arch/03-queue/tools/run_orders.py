"""注文の出来事（受付 → 支払い → 準備完了）を、4 人の受け手で処理する。
受け手は 5% の確率で、処理したあと消す前に落ちる（もう一度届く）。1 件だけ、毎回失敗する壊れたメッセージがある。

    python 16-arch/03-queue/tools/run_orders.py
"""

import json
import random
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import mq  # noqa: E402

ORDERS, WORKERS, CRASH = 100, 4, 0.05
STEPS = ["受付", "支払い", "準備完了"]


def events(seed=1603):
    rnd = random.Random(seed)
    ev = []
    for o in range(ORDERS):
        t = rnd.uniform(0, 60)
        for k, s in enumerate(STEPS):
            t += rnd.uniform(0.2, 3)
            ev.append((t, {"order": o, "status": s, "seq": k, "eid": f"{o}-{k}"}))
    ev.append((30.0, {"order": "壊れた", "status": "???", "seq": 0, "eid": "bad"}))
    return [e for _, e in sorted(ev, key=lambda x: x[0])]


def run(name, fifo, idem, max_receives, seed=7):
    rnd = random.Random(seed)
    now = [0.0]
    q = mq.Queue(clock=lambda: now[0], visibility=5, max_receives=max_receives, fifo=fifo)
    for e in events():
        q.send(e, group=str(e["order"]), dedup_id=e["eid"])
    status, points, applied = {}, {}, {}
    dup = mq.Idempotent()
    bad_tries, ticks = 0, 0
    while len(q) and ticks < 2000:
        got = q.receive(WORKERS)
        rnd.shuffle(got)                      # 4 人の終わる順はばらばら
        for m in got:
            e = m["body"]
            if e["eid"] == "bad":
                bad_tries += 1
                continue                      # 毎回失敗する（消さない）

            def apply():
                status[e["order"]] = e["status"]
                applied[e["order"]] = applied.get(e["order"], []) + [e["seq"]]
                if e["status"] == "支払い":
                    points[e["order"]] = points.get(e["order"], 0) + 10
            if idem:
                dup.handle(e["eid"], apply)
            else:
                apply()
            if rnd.random() < CRASH:
                continue                      # 処理したが、消す前に落ちた
            q.delete(m["receipt"])
        now[0] += 1
        ticks += 1
    wrong = sum(1 for o in range(ORDERS) if status.get(o) != "準備完了")
    backwards = sum(1 for o in range(ORDERS) if applied.get(o, []) != sorted(applied.get(o, [])))
    double = sum(1 for o in range(ORDERS) if points.get(o, 0) > 10)
    return {"name": name, "wrong_final": wrong, "out_of_order": backwards, "double_points": double,
            "bad_tries": bad_tries, "ticks": ticks, "left": len(q), "dlq": len(q.dlq)}


out = []
for args in (("ふつうのキュー", False, False, None), ("FIFO（注文ごと）", True, False, None),
             ("FIFO ＋ 二度処理しない", True, True, None), ("FIFO ＋ 二度処理しない ＋ DLQ", True, True, 3)):
    r = run(*args)
    out.append(r)
    print(f"{r['name']:<22} 最後の状態が違う {r['wrong_final']:>3}・順番が入れかわった {r['out_of_order']:>3}・"
          f"ポイント二重 {r['double_points']:>2}・壊れたものを試した {r['bad_tries']:>3} 回・"
          + (f"{r['ticks']} 秒で終わった" if not r["left"] else f"{r['ticks']} 秒たっても {r['left']} 件残る") + f"・DLQ {r['dlq']}")
(L / "out").mkdir(exist_ok=True)
(L / "out" / "orders.json").write_text(json.dumps(out, ensure_ascii=False))
