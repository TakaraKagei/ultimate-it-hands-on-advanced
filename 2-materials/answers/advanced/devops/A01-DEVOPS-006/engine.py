"""A01-DEVOPS-006-H1 の模範解答：ルール（データ）で、ワークフローや計画を調べる小さなポリシーエンジン。"""

import re

MISSING = object()


def walk(obj, path):
    """path（"jobs.*.steps.*.uses" のような形）の値を [(実際の道, 値)] で返す。
    "*" は dict の値・list の要素の全部。ない道は飛ばす。path が "" なら [("", obj)]。"""
    found = [("", obj)]
    for part in path.split(".") if path else []:
        nxt = []
        for where, v in found:
            if part == "*":
                items = v.items() if isinstance(v, dict) else enumerate(v) if isinstance(v, list) else []
            elif isinstance(v, dict) and part in v:
                items = [(part, v[part])]
            elif isinstance(v, list) and part.isdigit() and int(part) < len(v):
                items = [(part, v[int(part)])]
            else:
                items = []
            for k, x in items:
                nxt.append((f"{where}.{k}" if where else str(k), x))
        found = nxt
    return found


def value(obj, path, meta):
    """1つの値（なければ MISSING）。"$meta.x" は meta から取る。"""
    if path.startswith("$meta."):
        return meta.get(path[6:], MISSING)
    got = walk(obj, path)
    return got[0][1] if got else MISSING


def _has(v, x):
    return v == x or (isinstance(v, list) and x in v) or (isinstance(v, dict) and x in v)


def holds(cond, obj, meta):
    """条件 1 つが成り立つか。cond は {"path": 省略可, 演算: 値}。"""
    v = value(obj, cond.get("path", ""), meta) if cond.get("path") else obj
    op, x = next((k, w) for k, w in cond.items() if k != "path")
    if op == "exists":
        return (v is not MISSING) == x
    if op == "eq":
        return v == x
    if op == "ne":
        return v != x
    if op == "in":
        return v in x
    if op == "not_in":
        return v not in x
    if op == "match":
        return v is not MISSING and re.search(x, str(v)) is not None
    if op == "not_match":
        return v is MISSING or re.search(x, str(v)) is None
    if op == "contains":
        return isinstance(v, list) and x in v
    if op == "not_contains":
        return not (isinstance(v, list) and x in v)
    if op == "has":
        return v is not MISSING and _has(v, x)
    if op == "not_has":
        return v is MISSING or not _has(v, x)
    if op == "gte":
        return v is not MISSING and v >= x
    if op == "lte":
        return v is not MISSING and v <= x
    raise ValueError(f"知らない演算：{op}")


def evaluate(rules, item):
    """item（{"name","kind","meta","doc"}）について、ルールに合わないもの
    [{"rule","level","target","path","message"}] を返す（ルールの順・見つけた順）。"""
    doc, meta = item["doc"], item.get("meta", {})
    out = []
    for r in rules:
        if r["kind"] != item["kind"]:
            continue
        if not all(holds(c, doc, meta) for c in r.get("when", [])):
            continue
        sel = [(p, v) for p, v in walk(doc, r.get("select", "")) if all(holds(c, v, meta) for c in r.get("where", []))]
        f = {"rule": r["id"], "level": r["level"], "target": item["name"], "message": r.get("message", "")}
        if r.get("required") and not sel:
            out.append(dict(f, path=r.get("select", "")))
        for p, v in sel:
            if not all(holds(c, v, meta) for c in r.get("assert", [])):
                out.append(dict(f, path=p))
    return out


def decide(findings, exceptions, today):
    """(結果, 各見つけたものの状態の一覧)。状態は advisory → warn、hard → fail、
    soft → 期限内（expires >= today）の届けがあれば waived、なければ fail。hard に届けは効かない。
    結果は fail が 1 つでもあれば "fail"、warn があれば "warn"、なければ "pass"。"""
    def waived(f):
        return any(e["rule"] == f["rule"] and e["target"] == f["target"] and str(e["expires"]) >= today for e in exceptions)
    states = []
    for f in findings:
        if f["level"] == "advisory":
            s = "warn"
        elif f["level"] == "soft" and waived(f):
            s = "waived"
        else:
            s = "fail"
        states.append(dict(f, state=s))
    kinds = {s["state"] for s in states}
    return ("fail" if "fail" in kinds else "warn" if "warn" in kinds else "pass"), states


def exit_code(result, fail_on_warn=False):
    """conftest にならう。ふつうは fail だけ 1。fail_on_warn なら 0 なし・1 warn・2 fail。"""
    if fail_on_warn:
        return {"pass": 0, "warn": 1, "fail": 2}[result]
    return 1 if result == "fail" else 0


def stale(exceptions, today, rules):
    """見直す届け [(rule, target, 理由)]。理由は "expired"（期限切れ）か "hard"（hard のルールには効かない）。"""
    level = {r["id"]: r["level"] for r in rules}
    out = []
    for e in exceptions:
        if str(e["expires"]) < today:
            out.append((e["rule"], e["target"], "expired"))
        elif level.get(e["rule"]) == "hard":
            out.append((e["rule"], e["target"], "hard"))
    return out
