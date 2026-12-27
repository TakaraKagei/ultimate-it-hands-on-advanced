"""A01-CAP-002-H2 のチェック内容。"""

import json
import sys
import tempfile
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

from helpers import TARGET

sys.path.insert(0, str(TARGET))
sys.path.insert(0, str(TARGET / "tools"))


@contextmanager
def _server(stock=100, **kw):
    from app.server import make_server
    from app.store import Store
    users = json.loads((TARGET / "fixtures" / "users.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as d:
        st = Store(Path(d) / "day.db")
        st.seed("limited-blend", stock)
        srv = make_server(st, users, **kw)
        assert srv.server_address[0] == "127.0.0.1", "127.0.0.1 だけで待ち受ける"
        assert srv.request_queue_size >= 64, "同時の接続を受けられるよう、request_queue_size（listen の列）を 64 以上にする"
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            yield srv.server_address[1], list(users), st
        finally:
            srv.shutdown()
            srv.server_close()


def _call(*a, **kw):
    from client import call
    return call(*a, **kw)


def test_1_ログイン():
    with _server() as (port, tk, _):
        s, b, _ = _call(port, "POST", "/orders", None, {"sku": "limited-blend", "qty": 1}, key="k" * 10)
        assert s == 401 and set(b) == {"code", "message"}
        assert _call(port, "POST", "/orders", "not-a-token", {"sku": "limited-blend", "qty": 1}, key="k" * 10)[0] == 401
        assert _call(port, "GET", "/orders/abc", None)[0] == 401


def test_2_注文して見る():
    with _server() as (port, tk, _):
        k = uuid.uuid4().hex
        s, o, _ = _call(port, "POST", "/orders", tk[0], {"sku": "limited-blend", "qty": 2}, key=k)
        assert s == 201 and o["qty"] == 2
        s2, o2, _ = _call(port, "POST", "/orders", tk[0], {"sku": "limited-blend", "qty": 2}, key=k)
        assert s2 == 201 and o2["id"] == o["id"], "同じキーの送り直しには、同じ注文を返す"
        assert _call(port, "GET", f"/orders/{o['id']}", tk[0])[0] == 200
        assert _call(port, "GET", f"/orders/{o['id']}", tk[1])[0] == 404, "他人の注文は 404"
        assert _call(port, "GET", "/stock/limited-blend")[1] == {"sku": "limited-blend", "level": "many"}


def test_3_形のおかしい頼み():
    with _server() as (port, tk, _):
        bad = [({"sku": "limited-blend", "qty": 6}, "k" * 10), ({"sku": "limited-blend", "qty": 0}, "k" * 11),
               ({"sku": "limited-blend", "qty": 1, "user_id": "member-0002"}, "k" * 12),
               ({"sku": "limited-blend", "qty": "1"}, "k" * 13), ({"sku": "limited-blend", "qty": 1}, None),
               ({"sku": "limited-blend", "qty": 1}, "short")]
        for body, key in bad:
            s, b, _ = _call(port, "POST", "/orders", tk[0], body, key=key)
            assert s == 400 and b["code"], f"{body} / キー {key} は 400"


def test_4_連打には429():
    with _server(rate=1, burst=3) as (port, tk, _):
        codes, last = [], None
        for _ in range(6):
            last = _call(port, "POST", "/orders", tk[0], {"sku": "limited-blend", "qty": 1}, key=uuid.uuid4().hex)
            codes.append(last[0])
        assert codes[:3] == [201, 201, 201] and 429 in codes[3:], codes
        assert int(last[2]["Retry-After"]) >= 1 if last[0] == 429 else True
        assert _call(port, "POST", "/orders", tk[1], {"sku": "limited-blend", "qty": 1}, key=uuid.uuid4().hex)[0] == 201, "ほかの人は通る"


def test_5_契約と同時の注文():
    import contract
    rows = contract.run()
    bad = [f"{r['case']}（{r['status']}）：{'・'.join(r['problems'])}" for r in rows if r["problems"]]
    assert not bad, "仕様とちがう答え：" + "／".join(bad)
    with _server(stock=20, rate=1000, burst=1000) as (port, tk, st):
        with ThreadPoolExecutor(16) as ex:
            codes = list(ex.map(lambda t: _call(port, "POST", "/orders", t, {"sku": "limited-blend", "qty": 1},
                                                key=uuid.uuid4().hex)[0], tk[:80]))
        assert codes.count(201) == 20 and codes.count(409) == 60, codes
