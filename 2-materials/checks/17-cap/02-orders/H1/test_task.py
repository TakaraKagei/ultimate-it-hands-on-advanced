"""A01-CAP-002-H1 のチェック内容。"""

import sys
import tempfile
import threading
from pathlib import Path

from helpers import TARGET


def _store(d, **kw):
    sys.path.insert(0, str(TARGET))
    from app.store import Store
    return Store(Path(d) / "day.db", **kw)


def test_1_在庫のようす():
    with tempfile.TemporaryDirectory() as d:
        s = _store(d)
        s.seed("b", 100)
        assert s.stock_level("b") == "many" and s.stock_level("x") is None
        s.place_order("u1", "key-00001", "b", 5)
        for i in range(17):
            s.place_order("u1", f"key-1{i:04d}", "b", 5)
        assert s.stock_level("b") == "few", "残りが最初の 10% 以下なら few"
        s.place_order("u1", "key-20000", "b", 5)
        s.place_order("u1", "key-20001", "b", 5)
        assert s.stock_level("b") == "none"


def test_2_注文と自分の注文():
    with tempfile.TemporaryDirectory() as d:
        s = _store(d)
        s.seed("b", 10)
        r, o = s.place_order("u1", "key-00001", "b", 3)
        assert r == "created" and o["qty"] == 3 and o["status"] == "confirmed" and len(o["id"]) >= 16
        assert set(o) >= {"id", "sku", "qty", "status", "created_at"}
        assert s.get_order("u1", o["id"])["id"] == o["id"]
        assert s.get_order("u2", o["id"]) is None, "他人の注文は見えない"


def test_3_売り切れと商品なし():
    with tempfile.TemporaryDirectory() as d:
        s = _store(d)
        s.seed("b", 4)
        assert s.place_order("u1", "key-00001", "b", 5) == ("sold_out", None), "足りなければ 1 袋も引かない"
        assert s.place_order("u1", "key-00002", "b", 4)[0] == "created"
        assert s.place_order("u1", "key-00003", "x", 1) == ("no_sku", None)
        assert s.counts() == {"orders": 1, "sold": 4, "events": 1}


def test_4_同時に最後の10袋():
    with tempfile.TemporaryDirectory() as d:
        s = _store(d)
        s.seed("b", 10)
        res = []
        lock = threading.Lock()

        def buy(i):
            r = s.place_order(f"u{i}", f"key-{i:05d}", "b", 1)[0]
            with lock:
                res.append(r)
        ts = [threading.Thread(target=buy, args=(i,)) for i in range(50)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        assert res.count("created") == 10 and res.count("sold_out") == 40, res
        assert s.counts() == {"orders": 10, "sold": 10, "events": 10}
        assert s.stock_level("b") == "none"


def test_5_送り直しとイベント():
    with tempfile.TemporaryDirectory() as d:
        s = _store(d)
        s.seed("b", 100)
        r1, o1 = s.place_order("u1", "key-00001", "b", 2)
        r2, o2 = s.place_order("u1", "key-00001", "b", 2)
        assert (r1, r2) == ("created", "replayed") and o1["id"] == o2["id"]
        assert s.place_order("u1", "key-00001", "b", 3) == ("key_reused", None)
        assert s.place_order("u2", "key-00001", "b", 2)[0] == "created", "キーは利用者ごと"
        ev = s.pending_events()
        assert [e["type"] for e in ev] == ["order_confirmed"] * 2 and ev[0]["payload"]["id"] == o1["id"]
        s.mark_sent([ev[0]["id"]])
        assert [e["id"] for e in s.pending_events()] == [ev[1]["id"]]
