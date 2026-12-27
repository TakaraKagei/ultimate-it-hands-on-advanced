"""A01-CAP-003-H2 のチェック内容。"""

import sys
import tempfile
import threading
import time
from pathlib import Path

from helpers import TARGET

sys.path.insert(0, str(TARGET))
sys.path.insert(0, str(TARGET / "tools"))


class Counting:
    def __init__(self, delay=0.0):
        from payment import FakePayment
        self.p = FakePayment(delay)
        self.calls = 0

    def authorize(self, user, qty):
        self.calls += 1
        return self.p.authorize(user, qty)

    def void(self, a):
        self.p.void(a)


def _store(d):
    from app.payment_store import PaymentStore
    from app.store import Store
    s = PaymentStore(Path(d) / "day.db")
    assert isinstance(s, Store), "H1 の Store を受けつぐ"
    return s


def test_1_注文すると決済を1回確保():
    with tempfile.TemporaryDirectory() as d:
        s, pay = _store(d), Counting()
        s.seed("b", 10)
        r, o = s.place_order_paid("u1", "key-00001", "b", 2, pay)
        assert r == "created" and o["qty"] == 2 and pay.calls == 1 and pay.p.charged() == 1


def test_2_送り直しでは決済しない():
    with tempfile.TemporaryDirectory() as d:
        s, pay = _store(d), Counting()
        s.seed("b", 10)
        o1 = s.place_order_paid("u1", "key-00001", "b", 2, pay)[1]
        r, o2 = s.place_order_paid("u1", "key-00001", "b", 2, pay)
        assert r == "replayed" and o2["id"] == o1["id"]
        assert pay.calls == 1, "送り直しで、決済をもう一度確保している"


def test_3_注文にならなければ取り消す():
    with tempfile.TemporaryDirectory() as d:
        s, pay = _store(d), Counting()
        s.seed("b", 1)
        s.place_order_paid("u1", "key-00001", "b", 1, pay)
        assert s.place_order_paid("u2", "key-00002", "b", 1, pay)[0] == "sold_out"
        assert s.place_order_paid("u1", "key-00001", "b", 3, pay)[0] == "key_reused"
        assert pay.p.charged() == 1, "売り切れ・キーの使い回しのとき、確保した決済が残っている"


def test_4_決済をロックの外で待つ():
    with tempfile.TemporaryDirectory() as d:
        s, pay = _store(d), Counting(delay=0.05)
        s.seed("b", 100)
        ts = [threading.Thread(target=s.place_order_paid, args=(f"u{i}", f"key-{i:05d}", "b", 1, pay)) for i in range(20)]
        t0 = time.perf_counter()
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        took = time.perf_counter() - t0
        assert s.counts()["orders"] == 20
        assert took < 0.6, f"20 件で {took:.2f} 秒。決済（0.05 秒）を、DB のロックを持ったまま待っていないか"


def test_5_最後の5袋に20人():
    with tempfile.TemporaryDirectory() as d:
        s, pay = _store(d), Counting(delay=0.01)
        s.seed("b", 5)
        res = []
        lock = threading.Lock()

        def buy(i):
            r = s.place_order_paid(f"u{i}", f"key-{i:05d}", "b", 1, pay)[0]
            with lock:
                res.append(r)
        ts = [threading.Thread(target=buy, args=(i,)) for i in range(20)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        assert res.count("created") == 5 and res.count("sold_out") == 15
        assert pay.p.charged() == 5 and pay.p.voided == 15, "注文の数と、確保したままの決済の数が合わない"
