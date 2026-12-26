"""A01-OPS-007-H1 模範解答：ログの量を測り、費用を見積もる。"""

import gzip
import json
from pathlib import Path

GIB = 1024 ** 3


def load(path):
    """1 行ずつ読み、"_bytes"（その行の UTF-8 のバイト数 ＋ 改行 1）を足した dict のリスト。"""
    p = Path(path)
    opener = gzip.open if p.suffix == ".gz" else open
    rows = []
    with opener(p, "rt", encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if line:
                r = json.loads(line)
                r["_bytes"] = len(line.encode("utf-8")) + 1
                rows.append(r)
    return rows


def source(r):
    """出どころ：裏の仕事なら job の名前、そうでなければ route。"""
    return r.get("job") or r.get("route")


def volume_by(rows, key=lambda r: (r["level"], source(r))):
    """key ごとのバイト数。大きい順の [(key, bytes, 割合)]（割合は小数 4 桁）。"""
    v = {}
    for r in rows:
        k = key(r)
        v[k] = v.get(k, 0) + r["_bytes"]
    total = sum(v.values())
    return [(k, b, round(b / total, 4)) for k, b in sorted(v.items(), key=lambda x: -x[1])]


def field_bytes(rows, field):
    """そのフィールドが占めるバイト数（"field":値 の JSON の長さ ＋ 区切りの 1）。"""
    total = 0
    for r in rows:
        if field in r:
            total += len(json.dumps({field: r[field]}, ensure_ascii=False, separators=(",", ":")).encode()) - 2 + 1
    return total


def gzip_ratio(path):
    """圧縮前のバイト数 ÷ 圧縮後のファイルのバイト数（小数 1 桁）。"""
    raw = len(gzip.open(path, "rb").read())
    return round(raw / Path(path).stat().st_size, 1)


def gib_per_day(bytes_1h, instances=1):
    return bytes_1h * 24 * instances / GIB


def monthly_cost(gib_day, retention_days=30, price_gib=0.50, free_gib=50, free_days=30, price_keep=0.01, days=30):
    """1 か月の費用（ドル）。取り込みは無料分を引いて price_gib。free_days を超えて残す分は、
    ずっと続けたときにたまっている量 × price_keep。"""
    month = gib_day * days
    ingest = max(0.0, month - free_gib) * price_gib
    keep = gib_day * max(0, retention_days - free_days) * price_keep
    return {"gib_month": round(month, 1), "ingest": round(ingest, 2), "retention": round(keep, 2), "total": round(ingest + keep, 2)}
