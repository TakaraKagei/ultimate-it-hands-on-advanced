"""A01-SEC-004-H1 の模範解答：RBAC・ABAC・関係による認可を、1つの決まりで判定する。"""

import re

import yaml

OPS = {"==": lambda a, b: a == b, "!=": lambda a, b: a != b, "<": lambda a, b: a < b, "<=": lambda a, b: a <= b,
       ">": lambda a, b: a > b, ">=": lambda a, b: a >= b}
REL = re.compile(r"relation\(subject,\s*'(\w+)',\s*resource\.(\w+)\)")


def load(path):
    with open(path, encoding="utf-8") as f:
        p = yaml.safe_load(f) or {}
    return {"roles": p.get("roles", {}), "rules": p.get("rules", []), "relations": [tuple(r) for r in p.get("relations", [])],
            "derived": p.get("derived", {})}


def related(policy, subj, rel, obj):
    """subj が obj に対して rel の関係を持つか。derived にあれば、その書き方のどれか1つで成り立てばよい。
    "名前@たどる" は、(obj, たどる, X) と (subj, 名前, X) がどちらも事実にあること。"""
    facts = set(policy["relations"])
    for r in policy["derived"].get(rel, [rel]):
        name, _, via = r.partition("@")
        if not via and (subj, name, obj) in facts:
            return True
        if via and any(o1 == obj and v == via and (subj, name, x) in facts for o1, v, x in facts):
            return True
    return False


def _value(tok, subject, resource):
    if tok.startswith("subject."):
        return subject.get(tok[8:])
    if tok.startswith("resource."):
        return resource.get(tok[9:])
    if len(tok) >= 2 and tok[0] == tok[-1] == "'":
        return tok[1:-1]
    if re.fullmatch(r"-?\d+", tok):
        return int(tok)
    raise ValueError(f"読めない値：{tok}")


def holds(policy, expr, subject, resource):
    """条件の式を確かめる。"relation(subject, '関係', resource.属性)" か "左 演算子 右"。
    値がない（None）・型が比べられないときは False（安全な側に倒す）。読めない式は ValueError。eval は使わない。"""
    m = REL.fullmatch(expr.strip())
    if m:
        target = resource.get(m.group(2))
        return target is not None and related(policy, f"user:{subject['id']}", m.group(1), f"store:{target}")
    parts = expr.split()
    if len(parts) != 3 or parts[1] not in OPS:
        raise ValueError(f"読めない式：{expr}")
    a, b = _value(parts[0], subject, resource), _value(parts[2], subject, resource)
    if a is None or b is None:
        return False
    try:
        return OPS[parts[1]](a, b)
    except TypeError:
        return False


def evaluate(policy, subject, action, resource):
    """(許すか, 理由)。理由は "no_role"・"no_permission"・"condition:<式>"・"ok"。書いていないことは断る。"""
    perms = policy["roles"].get(subject.get("role"))
    if perms is None:
        return False, "no_role"
    if "*" not in perms and action not in perms:
        return False, "no_permission"
    for rule in policy["rules"]:
        if subject["role"] in rule.get("roles", []) and ("*" in rule.get("actions", []) or action in rule.get("actions", [])):
            if not holds(policy, rule["when"], subject, resource):
                return False, f"condition:{rule['when']}"
    return True, "ok"
