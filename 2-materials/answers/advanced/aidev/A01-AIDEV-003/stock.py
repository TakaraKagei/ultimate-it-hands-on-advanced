"""A01-AIDEV-003-H1 模範解答：AI に見せる在庫の道具（中身の処理と、道具の説明）。"""

import base64
import csv
from pathlib import Path

PUBLIC = ("item_id", "name", "store", "qty", "price_yen")   # 原価（cost_yen）は見せない
INTS = ("store", "qty", "cost_yen", "price_yen")

TOOLS = [
    {
        "name": "search_stock",
        "title": "在庫を探す",
        "description": "商品名の一部と店の番号で、在庫を探す。結果が多いときは next_cursor を cursor に渡すと続きを返す。原価は返さない。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "商品名の一部。空なら全部"},
                "store": {"type": "integer", "minimum": 1, "maximum": 40, "description": "店の番号（1〜40）"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50, "description": "1 回に返す数（既定 10）"},
                "cursor": {"type": "string", "description": "前の結果の next_cursor"},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "get_item",
        "title": "1 つの商品の在庫",
        "description": "商品 ID と店の番号で、1 つの商品の在庫を返す。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "item_id": {"type": "string", "description": "商品 ID（例：c1）"},
                "store": {"type": "integer", "minimum": 1, "maximum": 40},
            },
            "required": ["item_id", "store"],
            "additionalProperties": False,
        },
    },
]


def load(path):
    rows = []
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            rows.append({k: int(v) if k in INTS else v for k, v in r.items()})
    return rows


def public(row):
    return {k: row[k] for k in PUBLIC}


def check_args(schema, args):
    """入力の誤りのリスト。型・必須・知らない項目・最小と最大。"""
    if not isinstance(args, dict):
        return ["arguments は object にしてください"]
    errs, props = [], schema.get("properties", {})
    for k in schema.get("required", []):
        if k not in args:
            errs.append(f"{k} がありません")
    for k, v in args.items():
        p = props.get(k)
        if p is None:
            if schema.get("additionalProperties") is False:
                errs.append(f"{k} は使えません")
            continue
        if p["type"] == "integer":
            if not isinstance(v, int) or isinstance(v, bool):
                errs.append(f"{k} は整数にしてください")
                continue
            if "minimum" in p and v < p["minimum"] or "maximum" in p and v > p["maximum"]:
                errs.append(f"{k} は {p.get('minimum')}〜{p.get('maximum')} にしてください")
        elif p["type"] == "string" and not isinstance(v, str):
            errs.append(f"{k} は文字列にしてください")
    return errs


def _encode(offset):
    return base64.urlsafe_b64encode(f"o:{offset}".encode()).decode()


def _decode(cursor):
    try:
        tag, n = base64.urlsafe_b64decode(cursor.encode()).decode().split(":")
        assert tag == "o" and int(n) >= 0
        return int(n)
    except Exception:
        raise ValueError("cursor が正しくありません。前の結果の next_cursor をそのまま渡してください")


def search(rows, query="", store=None, limit=10, cursor=None):
    hits = [r for r in rows if query.lower() in r["name"].lower() and (store is None or r["store"] == store)]
    hits.sort(key=lambda r: (r["store"], r["item_id"]))
    start = _decode(cursor) if cursor else 0
    page = hits[start:start + limit]
    nxt = _encode(start + limit) if start + limit < len(hits) else None
    return {"items": [public(r) for r in page], "total": len(hits), "next_cursor": nxt}


def get_item(rows, item_id, store):
    for r in rows:
        if r["item_id"] == item_id and r["store"] == store:
            return public(r)
    raise LookupError(f"店 {store} に商品 {item_id} はありません。search_stock で探してください")


def call(rows, name, args):
    """道具を名前で動かす。知らない道具は KeyError、入力の誤りは ValueError。"""
    tool = next((t for t in TOOLS if t["name"] == name), None)
    if tool is None:
        raise KeyError(name)
    errs = check_args(tool["inputSchema"], args)
    if errs:
        raise ValueError("入力が正しくありません：" + "、".join(errs))
    if name == "search_stock":
        return search(rows, **args)
    return get_item(rows, **args)
