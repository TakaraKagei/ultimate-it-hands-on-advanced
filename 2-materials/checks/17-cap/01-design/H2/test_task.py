"""A01-CAP-001-H2 のチェック内容。"""

import json
import sys

from helpers import TARGET


def _spec():
    return json.loads((TARGET / "spec" / "openapi.json").read_text(encoding="utf-8"))


def _promises():
    sys.path.insert(0, str(TARGET / "tools"))
    import promises
    return promises


def test_1_形():
    s = _spec()
    assert s["openapi"].startswith("3.1"), "OpenAPI 3.1 で書く"
    assert s["info"]["title"] and s["info"]["version"]
    assert set(s["paths"]) == {"/orders", "/orders/{orderId}", "/stock/{sku}"}
    ids = [o["operationId"] for p in s["paths"].values() for o in p.values()]
    assert sorted(ids) == ["createOrder", "getOrder", "getStock"]


def test_2_参照がたどれる():
    s = _spec()
    text = json.dumps(s)
    for name in ("OrderRequest", "Order", "Stock", "Error"):
        assert name in s["components"]["schemas"], f"components.schemas.{name} がない"
    import re
    for ref in re.findall(r'"\$ref": "#/components/schemas/(\w+)"', text):
        assert ref in s["components"]["schemas"], f"{ref} への参照がたどれない"
    assert s["components"]["securitySchemes"]["bearer"] == {"type": "http", "scheme": "bearer"}


def test_3_約束を全部書き表している():
    res = _promises().promises(_spec())
    bad = [k for k, ok in res.items() if not ok]
    assert not bad, "書き表していない約束：" + "／".join(bad)


def test_4_注文の形():
    s = _spec()
    o = s["components"]["schemas"]["Order"]
    assert set(o["required"]) >= {"id", "sku", "qty", "status", "created_at"}
    r = s["components"]["schemas"]["OrderRequest"]
    assert set(r["required"]) == {"sku", "qty"} and r.get("additionalProperties") is False, "知らない項目（user_id など）を受け付けない"
    assert s["components"]["schemas"]["Stock"]["properties"]["level"]["enum"] == ["many", "few", "none"]


def test_5_失敗の形をそろえる():
    s = _spec()
    for path, item in s["paths"].items():
        for method, o in item.items():
            for code, r in o["responses"].items():
                if code.startswith(("4", "5")):
                    ref = r["content"]["application/json"]["schema"]["$ref"]
                    assert ref.endswith("/Error"), f"{method.upper()} {path} の {code} は Error の形で返す"
    assert "Idempotency-Key" in json.dumps(s["paths"]["/orders"]["post"]["parameters"])
    assert s["servers"][0]["url"].startswith("http://127.0.0.1:")
