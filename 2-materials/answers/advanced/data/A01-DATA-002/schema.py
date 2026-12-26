"""A01-DATA-002-H1 模範解答：1 行ずつ、決めた形（スキーマ）に合うかを確かめる。標準ライブラリだけ。"""

import csv
import re
from datetime import date

CATS = ["コーヒー", "紅茶", "ジュース", "サンド", "ケーキ", "焼き菓子", "豆", "グッズ"]
SCHEMA = {
    "date": {"type": "date"},
    "store_id": {"type": "int", "min": 1},
    "category": {"type": "str", "allowed": CATS},
    "qty": {"type": "int", "min": 0},
    "sales": {"type": "int", "min": 0},
}
KEY = ("date", "store_id", "category")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def read(path):
    """(見出しのリスト, 行の dict のリスト)。"""
    with open(path, encoding="utf-8", newline="") as f:
        r = csv.DictReader(f)
        return list(r.fieldnames or []), list(r)


def check_header(header, schema=SCHEMA):
    """{"missing": [足りない列], "extra": [知らない列]}（どちらも見出しの順・スキーマの順）。"""
    return {"missing": [c for c in schema if c not in header], "extra": [c for c in header if c not in schema]}


def parse_value(text, spec):
    """(値, 誤りの名前 または None)。誤りの名前は "null"・"type"・"min"・"allowed"。"""
    if text is None or text.strip() == "":
        return None, "null"
    t = spec["type"]
    try:
        if t == "int":
            v = int(text)
        elif t == "date":
            if not DATE.fullmatch(text):
                return None, "type"
            v = date.fromisoformat(text)
        else:
            v = text
    except ValueError:
        return None, "type"
    if "min" in spec and v < spec["min"]:
        return v, "min"
    if "allowed" in spec and v not in spec["allowed"]:
        return v, "allowed"
    return v, None


def validate(rows, stores, schema=SCHEMA, key=KEY):
    """問題のリスト [(行番号, 列, 誤りの名前)]。行番号はファイルの行（見出しが 1、最初のデータが 2）。
    列ごとの誤りのほかに、key が前の行と同じなら (行, "key", "duplicate")、
    store_id が stores にないなら (行, "store_id", "unknown_store")。"""
    problems, seen = [], set()
    for i, row in enumerate(rows, start=2):
        vals = {}
        for col, spec in schema.items():
            v, err = parse_value(row.get(col), spec)
            vals[col] = v
            if err:
                problems.append((i, col, err))
        if vals["store_id"] is not None and vals["store_id"] not in stores:
            problems.append((i, "store_id", "unknown_store"))
        k = tuple(row.get(c) for c in key)
        if k in seen:
            problems.append((i, "key", "duplicate"))
        seen.add(k)
    return problems


def split(rows, problems):
    """(問題のない行, 問題のある行) に分ける。"""
    bad = {i for i, _, _ in problems}
    good = [r for i, r in enumerate(rows, start=2) if i not in bad]
    return good, [r for i, r in enumerate(rows, start=2) if i in bad]


def summary(problems):
    """{(列, 誤りの名前): 件数}"""
    out = {}
    for _, col, err in problems:
        out[(col, err)] = out.get((col, err), 0) + 1
    return out
