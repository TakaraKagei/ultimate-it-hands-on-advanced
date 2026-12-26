"""A01-OPS-007-H2 模範解答：ログを減らす方針を作り、調べものに困らないかを確かめる。"""

import hashlib
import random
import re

LEVELS = {"DEBUG": 5, "INFO": 9, "WARN": 13, "ERROR": 17}
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def by_request(rows):
    out = {}
    for r in rows:
        if r.get("req"):
            out.setdefault(r["req"], []).append(r)
    return out


def drop_below(rows, level="WARN"):
    """素朴な方針：level より軽い行を全部捨てる。"""
    return [r for r in rows if LEVELS[r["level"]] >= LEVELS[level]]


def random_lines(rows, rate, seed=0):
    """素朴な方針：1 行ずつ、でたらめに rate の割合だけ残す。"""
    rng = random.Random(seed)
    return [r for r in rows if rng.random() < rate]


def keep_hash(req, rate):
    """リクエストの ID から決まる、0 以上 1 未満の値が rate より小さいか（同じ ID なら毎回同じ答え）。"""
    h = int.from_bytes(hashlib.sha256(req.encode()).digest()[:8], "big")
    return h / 2 ** 64 < rate


def redact(r):
    """メールアドレスを ***@ドメイン に置きかえた、新しい dict。"""
    def mask(v):
        if isinstance(v, str):
            return EMAIL.sub(lambda m: "***@" + m.group().split("@")[1], v)
        if isinstance(v, dict):
            return {k: mask(x) for k, x in v.items()}
        if isinstance(v, list):
            return [mask(x) for x in v]
        return v
    return mask(r)


def important(group, slow_ms=1000):
    """そのリクエストを、全部残すべきか：WARN 以上・status 500 以上・slow_ms 以上。"""
    return any(LEVELS[r["level"]] >= LEVELS["WARN"] or r.get("status", 0) >= 500 or r.get("ms", 0) >= slow_ms for r in group)


def smart(rows, rate=0.1, slow_ms=1000):
    """リクエストごとに決める方針。
    - 裏の仕事の DEBUG（req がない）は捨てる
    - /healthz は status が 200 なら捨てる
    - 大事なリクエストは、DEBUG も含めて全部残す（sample_rate 1）
    - ほかは keep_hash で rate の割合だけ残し、DEBUG は捨てる（sample_rate rate）
    - 残す行は redact し、sample_rate を付ける
    """
    groups = by_request(rows)
    decision = {}
    for req, g in groups.items():
        if g[0]["route"] == "/healthz" and all(r.get("status", 200) < 300 for r in g):
            decision[req] = None
        elif important(g, slow_ms):
            decision[req] = 1.0
        elif keep_hash(req, rate):
            decision[req] = rate
        else:
            decision[req] = None
    out = []
    for r in rows:
        d = decision.get(r.get("req"))
        if d is None or (d < 1 and r["level"] == "DEBUG"):
            continue
        k = redact(r)
        k["sample_rate"] = d
        out.append(k)
    return out


def evaluate(before, after, slow_ms=1000):
    """方針の結果：
    bytes_pct：残ったバイトの割合（%、小数 1 桁。after の _bytes は元の行のまま数える）
    errors_complete：失敗した（500）リクエストのうち、DEBUG 以外の行が全部残った割合
    slow_kept：遅いリクエストのうち、終わりの行が残った割合
    pii_lines：メールアドレスがそのまま残った行の数
    """
    import json
    kept = {(r.get("req"), r["ts"], r["msg"]) for r in after}
    g = by_request(before)
    err = [x for x in g.values() if any(r.get("status", 0) >= 500 for r in x)]
    slow = [x for x in g.values() if any(r.get("ms", 0) >= slow_ms for r in x)]

    def has(r):
        return (r.get("req"), r["ts"], r["msg"]) in kept

    complete = sum(all(has(r) for r in x if r["level"] != "DEBUG") for x in err)
    slow_ok = sum(any(has(r) and r["msg"] == "request end" for r in x) for x in slow)
    pii = sum(bool(EMAIL.search(json.dumps(r, ensure_ascii=False)) and "***@" not in json.dumps(r, ensure_ascii=False)) for r in after)
    return {"bytes_pct": round(100 * sum(r["_bytes"] for r in after) / sum(r["_bytes"] for r in before), 1),
            "errors_complete": round(complete / len(err), 4), "slow_kept": round(slow_ok / len(slow), 4), "pii_lines": pii}


def error_rate(rows, route, weighted=True):
    """終わりの行から、route の失敗の割合（%、小数 2 桁）。weighted なら 1 / sample_rate で数え直す。
    終わりの行が 1 つもなければ None（求められない）。"""
    total = bad = 0.0
    for r in rows:
        if r.get("route") == route and r["msg"] == "request end":
            w = 1 / r.get("sample_rate", 1) if weighted else 1
            total += w
            bad += w * (r.get("status", 0) >= 500)
    return round(100 * bad / total, 2) if total else None
