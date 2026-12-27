"""API の仕様（OpenAPI の JSON）が、打ち合わせの「お客さまとの約束」を書き表しているかを確かめる。

    python 17-cap/day/tools/promises.py                       # 自分の spec/openapi.json
    python 17-cap/day/tools/promises.py review/ai_openapi.json  # AI が書いた案
"""

import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent


def op(spec, path, method):
    return spec.get("paths", {}).get(path, {}).get(method, {})


def resolve(spec, schema):
    ref = (schema or {}).get("$ref")
    if ref:
        node = spec
        for p in ref.lstrip("#/").split("/"):
            node = node.get(p, {})
        return node
    return schema or {}


def body_schema(spec, o):
    return resolve(spec, o.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema"))


def promises(spec):
    post = op(spec, "/orders", "post")
    get = op(spec, "/orders/{orderId}", "get")
    stock = op(spec, "/stock/{sku}", "get")
    qty = body_schema(spec, post).get("properties", {}).get("qty", {})
    stock_props = resolve(spec, stock.get("responses", {}).get("200", {}).get("content", {})
                          .get("application/json", {}).get("schema")).get("properties", {})
    keys = [p for p in post.get("parameters", []) if p.get("name", "").lower() == "idempotency-key" and p.get("in") == "header"]
    r429 = post.get("responses", {}).get("429", {})
    return {
        "1 回の注文で 5 袋まで（qty は 1〜5）": qty.get("minimum") == 1 and qty.get("maximum") == 5,
        "売り切れを伝える（409）": "409" in post.get("responses", {}),
        "2 回送っても 1 回（Idempotency-Key が必須）": bool(keys) and keys[0].get("required") is True,
        "混みすぎたら待つ時間を伝える（429 と Retry-After）": "Retry-After" in r429.get("headers", {}),
        "ログインが要る（注文と注文を見る API に security）": bool(post.get("security")) and bool(get.get("security")),
        "他人の注文は、あるかどうかも教えない（403 でなく 404）": "404" in get.get("responses", {}) and "403" not in get.get("responses", {}),
        "注文したのが誰かは、ログインから決める（本文に user_id がない）": "user_id" not in body_schema(spec, post).get("properties", {}),
        "在庫は数ではなく段階で返す": "remaining" not in stock_props and "level" in stock_props,
        "作れたら 201": "201" in post.get("responses", {}),
    }


if __name__ == "__main__":
    f = Path(sys.argv[1]) if len(sys.argv) > 1 else L / "spec" / "openapi.json"
    if not f.is_absolute():
        f = L / f
    spec = json.loads(f.read_text(encoding="utf-8"))
    res = promises(spec)
    for k, ok in res.items():
        print(f"  {'○' if ok else '×'} {k}")
    print(f"\n{f.name}：約束 {len(res)} のうち {sum(res.values())} を書き表している")
