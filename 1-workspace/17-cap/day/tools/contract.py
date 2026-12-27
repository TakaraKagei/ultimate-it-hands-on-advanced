"""動いている API が、spec/openapi.json の約束（契約）どおりに答えるかを確かめる。

    python 17-cap/day/tools/contract.py

自分の app/store.py・app/server.py を、空の DB で 127.0.0.1 の空いているポートに起動して試す。
"""

import json
import sys
import tempfile
import threading
import uuid
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
sys.path.insert(0, str(L / "tools"))
from client import call  # noqa: E402


def resolve(spec, schema):
    while schema and "$ref" in schema:
        node = spec
        for p in schema["$ref"].lstrip("#/").split("/"):
            node = node[p]
        schema = node
    return schema or {}


def check_body(spec, schema, body):
    """足りない項目・enum の外の値を返す（空なら合っている）。"""
    s = resolve(spec, schema)
    bad = []
    if not isinstance(body, dict):
        return ["JSON のオブジェクトではない"]
    for k in s.get("required", []):
        if k not in body:
            bad.append(f"{k} がない")
    for k, p in s.get("properties", {}).items():
        if k in body and "enum" in p and body[k] not in p["enum"]:
            bad.append(f"{k}={body[k]} は {p['enum']} にない")
    return bad


def cases(port, tokens):
    a, b = tokens[0], tokens[1]
    k = uuid.uuid4().hex
    s, o, _ = call(port, "POST", "/orders", a, {"sku": "limited-blend", "qty": 2}, key=k)
    oid = (o or {}).get("id", "x")
    yield "注文する", "/orders", "post", (s, o, _)
    yield "同じキーで送り直す", "/orders", "post", call(port, "POST", "/orders", a, {"sku": "limited-blend", "qty": 2}, key=k)
    yield "同じキーで別の中身", "/orders", "post", call(port, "POST", "/orders", a, {"sku": "limited-blend", "qty": 3}, key=k)
    yield "ログインなし", "/orders", "post", call(port, "POST", "/orders", None, {"sku": "limited-blend", "qty": 1}, key=uuid.uuid4().hex)
    yield "6 袋", "/orders", "post", call(port, "POST", "/orders", a, {"sku": "limited-blend", "qty": 6}, key=uuid.uuid4().hex)
    yield "user_id を送る", "/orders", "post", call(port, "POST", "/orders", a, {"sku": "limited-blend", "qty": 1, "user_id": "member-0001"}, key=uuid.uuid4().hex)
    yield "キーなし", "/orders", "post", call(port, "POST", "/orders", a, {"sku": "limited-blend", "qty": 1})
    yield "売り切れ", "/orders", "post", call(port, "POST", "/orders", b, {"sku": "sold-out-blend", "qty": 1}, key=uuid.uuid4().hex)
    yield "自分の注文を見る", "/orders/{orderId}", "get", call(port, "GET", f"/orders/{oid}", a)
    yield "他人の注文を見る", "/orders/{orderId}", "get", call(port, "GET", f"/orders/{oid}", b)
    yield "在庫を見る", "/stock/{sku}", "get", call(port, "GET", "/stock/limited-blend")
    yield "ない商品の在庫", "/stock/{sku}", "get", call(port, "GET", "/stock/no-such")
    last = None
    for _ in range(30):
        last = call(port, "POST", "/orders", b, {"sku": "limited-blend", "qty": 1}, key=uuid.uuid4().hex)
        if last[0] == 429:
            break
    yield "連打する", "/orders", "post", last


def run(store_cls=None, server_mod=None):
    if store_cls is None:
        from app.store import Store as store_cls
    if server_mod is None:
        import app.server as server_mod
    spec = json.loads((L / "spec" / "openapi.json").read_text(encoding="utf-8"))
    users = json.loads((L / "fixtures" / "users.json").read_text(encoding="utf-8"))
    rows = []
    with tempfile.TemporaryDirectory() as d:
        st = store_cls(Path(d) / "day.db")
        st.seed("limited-blend", 100)
        st.seed("sold-out-blend", 0)
        srv = server_mod.make_server(st, users)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            for name, path, method, (status, body, headers) in cases(srv.server_address[1], list(users)):
                op = spec["paths"][path][method]
                r = op["responses"].get(str(status))
                problems = []
                if r is None:
                    problems.append(f"{status} は仕様にない")
                else:
                    sch = r.get("content", {}).get("application/json", {}).get("schema")
                    if sch:
                        problems += check_body(spec, sch, body)
                    for h in r.get("headers", {}):
                        if h not in headers:
                            problems.append(f"{h} ヘッダーがない")
                rows.append({"case": name, "status": status, "problems": problems})
        finally:
            srv.shutdown()
            srv.server_close()
    return rows


if __name__ == "__main__":
    rows = run()
    for r in rows:
        print(f"  {'○' if not r['problems'] else '×'} {r['case']:<12} {r['status']}  {'・'.join(r['problems'])}")
    print(f"\n契約どおり：{sum(not r['problems'] for r in rows)} / {len(rows)}")
