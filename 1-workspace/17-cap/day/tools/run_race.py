"""自分の app/store.py・app/server.py と、AI が最初に書いた NaiveStore を、同じ混み方で比べる。

1. 最後の 50 袋に、200 人が同時に 1 袋ずつ注文する
2. 通信が切れたことにして、100 人が同じ注文を 3 回ずつ送り直す（同じ Idempotency-Key）

    python 17-cap/day/tools/run_race.py
"""

import json
import sys
import tempfile
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
sys.path.insert(0, str(L / "tools"))
from app.server import make_server  # noqa: E402
from app.store import Store  # noqa: E402
from client import call  # noqa: E402
from naive_store import NaiveStore  # noqa: E402

users = json.loads((L / "fixtures" / "users.json").read_text(encoding="utf-8"))
tokens = list(users)


def run(store_cls, label):
    with tempfile.TemporaryDirectory() as d:
        st = store_cls(Path(d) / "day.db")
        st.seed("limited-blend", 50)
        srv = make_server(st, users, rate=1000, burst=1000)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        port = srv.server_address[1]
        res = {}
        with ThreadPoolExecutor(64) as ex:
            codes = list(ex.map(lambda t: call(port, "POST", "/orders", t, {"sku": "limited-blend", "qty": 1},
                                              key=uuid.uuid4().hex)[0], tokens[:200]))
        c1 = st.counts()
        res["race"] = {"201": codes.count(201), "409": codes.count(409), "sold": c1["sold"], "events": c1["events"]}
        st.seed("limited-blend", 1000)
        before = st.counts()["orders"]
        jobs = [(t, uuid.uuid4().hex) for t in tokens[200:300]]
        with ThreadPoolExecutor(64) as ex:
            list(ex.map(lambda tk: call(port, "POST", "/orders", tk[0], {"sku": "limited-blend", "qty": 1}, key=tk[1]),
                        [j for j in jobs for _ in range(3)]))
        res["retry"] = {"people": len(jobs), "orders": st.counts()["orders"] - before}
        srv.shutdown()
        srv.server_close()
    r = res["race"]
    print(f"  {label:<14} 最後の 50 袋：201 が {r['201']} 件・409 が {r['409']} 件・売れた数 {r['sold']}（売りすぎ {max(0, r['sold'] - 50)}）・"
          f"イベント {r['events']}｜送り直し：{res['retry']['people']} 人で注文 {res['retry']['orders']} 件")
    return res


print("== 同じ混み方で比べる")
out = {"naive": run(NaiveStore, "AI の最初の案"), "mine": run(Store, "自分の store")}
(L / "out").mkdir(exist_ok=True)
(L / "out" / "race.json").write_text(json.dumps(out, ensure_ascii=False))
