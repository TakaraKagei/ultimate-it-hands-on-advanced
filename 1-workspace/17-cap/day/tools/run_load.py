"""自分の perf/loadgen.py で、遅さを正しく測り、決済を足した注文 API の限界を探す。

1. サーバーが 1 秒止まったとき：closed_loop と open_loop で、p99 がどう見えるか
2. 頼みの 2 割が注文（決済 15 ミリ秒つき）、8 割が在庫を見る。1 秒の件数を上げて p99 を測る
   AI の版（決済をロックの中で待つ）と、自分の版（app/payment_store.py）を比べる
3. 最後の 100 袋に 300 人：決済の確保が、注文の数より多く残らないか

    python 17-cap/day/tools/run_load.py
"""

import json
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
sys.path.insert(0, str(L / "tools"))
from ai_payment_store import AIPaymentStore  # noqa: E402
from app.payment_store import PaymentStore  # noqa: E402
from app.server import make_server  # noqa: E402
from client import call  # noqa: E402
from payment import FakePayment  # noqa: E402
from perf import loadgen  # noqa: E402

users = json.loads((L / "fixtures" / "users.json").read_text(encoding="utf-8"))
tokens = list(users)
out = {}


class Paid:
    """server.py から見ると、ふつうの store。注文だけ決済つきにする。"""

    def __init__(self, store, payment):
        self.store, self.payment = store, payment

    def place_order(self, user, key, sku, qty):
        return self.store.place_order_paid(user, key, sku, qty, self.payment)

    def __getattr__(self, name):
        return getattr(self.store, name)


print("== 1. サーバーが 1 秒止まったとき（ふだんは 1 件 5 ミリ秒）")
t0 = time.perf_counter()


def stalling(i):
    now = time.perf_counter() - t0
    if 1.5 <= now < 2.5:
        time.sleep(2.5 - now)
    time.sleep(0.005)
    return 200


out["omission"] = {}
for name, fn in (("closed_loop（4 人）", lambda: loadgen.closed_loop(stalling, 4, 4)),
                 ("open_loop（1 秒 400 件）", lambda: loadgen.open_loop(stalling, 400, 4))):
    t0 = time.perf_counter()
    s = loadgen.summarize(fn())
    out["omission"][name] = s
    print(f"  {name:<20} {s['count']:>5} 件・p50 {s['p50_ms']:6.1f} ms・p99 {s['p99_ms']:7.1f} ms・最大 {s['max_ms']:7.1f} ms")


def serve(store_cls, stock):
    d = tempfile.mkdtemp()
    st = store_cls(Path(d) / "day.db")
    st.seed("limited-blend", stock)
    pay = FakePayment()
    srv = make_server(Paid(st, pay), users, rate=10_000, burst=10_000)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, st, pay


def mixed(port):
    def send(i):
        if i % 5 == 0:
            return call(port, "POST", "/orders", tokens[i % len(tokens)], {"sku": "limited-blend", "qty": 1},
                        key=uuid.uuid4().hex)[0]
        return call(port, "GET", "/stock/limited-blend")[0]
    return send


print("\n== 2. 1 秒の件数を上げる（2 割が決済つきの注文）。目標は p99 300 ミリ秒")
out["sweep"] = {}
for label, cls in (("AI の版", AIPaymentStore), ("自分の版", PaymentStore)):
    out["sweep"][label] = {}
    for rate in (50, 100, 200, 300, 400, 600):
        srv, st, pay = serve(cls, 10**6)
        s = loadgen.summarize(loadgen.open_loop(mixed(srv.server_address[1]), rate, 4))
        srv.shutdown()
        srv.server_close()
        out["sweep"][label][rate] = s
        ok = "○" if s["p99_ms"] <= 300 else "×"
        print(f"  {label:<6} 1 秒 {rate:>3} 件：p50 {s['p50_ms']:7.1f} ms・p99 {s['p99_ms']:8.1f} ms {ok}")

print("\n== 3. 最後の 100 袋に 300 人（決済の確保が残らないか）")
out["sold_out"] = {}
for label, cls in (("AI の版", AIPaymentStore), ("自分の版", PaymentStore)):
    srv, st, pay = serve(cls, 100)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(64) as ex:
        list(ex.map(lambda t: call(srv.server_address[1], "POST", "/orders", t, {"sku": "limited-blend", "qty": 1},
                                   key=uuid.uuid4().hex), tokens))
    srv.shutdown()
    srv.server_close()
    c = st.counts()
    out["sold_out"][label] = {"orders": c["orders"], "charged": pay.charged(), "voided": pay.voided}
    print(f"  {label:<6} 注文 {c['orders']} 件・確保したままの決済 {pay.charged()} 件・取り消した確保 {pay.voided} 件")
(L / "out").mkdir(exist_ok=True)
(L / "out" / "load.json").write_text(json.dumps(out, ensure_ascii=False))
