"""A01-WEB-003-H2 のチェック内容。"""

import threading
import time

from helpers import load


def test_1_エラーの形():
    I = load("idem")
    assert I.problem(404, "Not Found") == {"type": "about:blank", "title": "Not Found", "status": 404}
    d = I.problem(409, "Conflict", "まだ処理中", instance="/v1/orders/7", retry_after=1)
    assert d == {"type": "about:blank", "title": "Conflict", "status": 409, "detail": "まだ処理中",
                 "instance": "/v1/orders/7", "retry_after": 1}


def test_2_指紋():
    I = load("idem")
    a = I.fingerprint("POST", "/v1/orders", b'{"qty": 2, "name": "coffee"}')
    assert a == I.fingerprint("post", "/v1/orders", b'{\n  "name": "coffee",\n  "qty": 2\n}'), "キーの順や空白は無視"
    assert a != I.fingerprint("POST", "/v1/orders", b'{"qty": 3, "name": "coffee"}')
    assert a != I.fingerprint("POST", "/v2/orders", b'{"qty": 2, "name": "coffee"}')
    assert len(a) == 64
    assert I.fingerprint("POST", "/x", b"\xff\xfe") != I.fingerprint("POST", "/x", b"\xff")


def test_3_一度だけ():
    I = load("idem")
    s = I.IdempotencyStore()
    calls = []

    def do():
        calls.append(1)
        return 201, {"id": len(calls)}

    assert I.handle(s, "k1", "POST", "/o", b'{"a":1}', do) == (201, {"id": 1}, False)
    assert I.handle(s, "k1", "POST", "/o", b'{ "a" : 1 }', do) == (201, {"id": 1}, True)
    assert len(calls) == 1
    st, body, rep = I.handle(s, "k1", "POST", "/o", b'{"a":2}', do)
    assert (st, body["status"], rep) == (422, 422, False) and len(calls) == 1
    st, body, rep = I.handle(s, None, "POST", "/o", b'{"a":1}', do)
    assert st == 400 and body["status"] == 400


def test_4_処理中():
    I = load("idem")
    s = I.IdempotencyStore()
    started = threading.Event()

    def slow():
        started.set()
        time.sleep(0.2)
        return 201, {"id": 1}

    out = {}
    t = threading.Thread(target=lambda: out.setdefault("a", I.handle(s, "k", "POST", "/o", b"{}", slow)))
    t.start()
    started.wait()
    st, body, _ = I.handle(s, "k", "POST", "/o", b"{}", slow)
    t.join()
    assert st == 409 and body["status"] == 409
    assert out["a"][0] == 201


def test_5_失敗と期限():
    I = load("idem")
    now = [1000.0]
    s = I.IdempotencyStore(ttl=60, clock=lambda: now[0])

    def boom():
        raise RuntimeError("在庫の確認に失敗")

    st, body, _ = I.handle(s, "k", "POST", "/o", b"{}", boom)
    assert st == 500 and body["status"] == 500
    assert I.handle(s, "k", "POST", "/o", b"{}", lambda: (201, {"id": 9}))[0] == 201, "失敗したら、やり直せる"
    now[0] += 30
    assert s.begin("k", I.fingerprint("POST", "/o", b"{}"))[0] == "replay"
    s.begin("other", "fp")
    now[0] += 60
    assert s.purge() == 2, "期限（60秒）を過ぎたものを消す"
    assert s.begin("k", I.fingerprint("POST", "/o", b"{}"))[0] == "new"
