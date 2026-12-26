"""直した版：認可を policy/policy.yaml の決まり1か所にまとめた（教材用の小さな実装）。

    python store_api_fixed.py [ポート]
"""

import re
import sys
from pathlib import Path

import yaml
from server import serve

POLICY = yaml.safe_load((Path(__file__).resolve().parent.parent / "policy" / "policy.yaml").read_text(encoding="utf-8"))


def related(subj, rel, obj):
    facts = {tuple(f) for f in POLICY["relations"]}
    for r in POLICY["derived"].get(rel, [rel]):
        name, _, via = r.partition("@")
        if not via and (subj, name, obj) in facts:
            return True
        if via and any((subj, name, o2) in facts for (o1, v, o2) in facts if o1 == obj and v == via):
            return True
    return False


def value(tok, user, res):
    if tok.startswith("subject."):
        return user.get(tok[8:])
    if tok.startswith("resource."):
        return res.get(tok[9:])
    if tok.startswith("'"):
        return tok.strip("'")
    return int(tok)


def holds(expr, user, res):
    m = re.fullmatch(r"relation\(subject, '(\w+)', resource\.(\w+)\)", expr)
    if m:
        return res.get(m.group(2)) is not None and related(f"user:{user['id']}", m.group(1), f"store:{res[m.group(2)]}")
    a, op, b = expr.split()
    x, y = value(a, user, res), value(b, user, res)
    if x is None or y is None:
        return False
    return {"==": x == y, "<=": x <= y}[op]


def allowed(user, action, res, headers):
    perms = POLICY["roles"].get(user["role"])
    if perms is None:
        return False, "役割がない"
    if "*" not in perms and action not in perms:
        return False, "その役割ではできない"
    for rule in POLICY["rules"]:
        if user["role"] in rule["roles"] and ("*" in rule["actions"] or action in rule["actions"]):
            if not holds(rule["when"], user, res):
                return False, f"条件を満たさない：{rule['when']}"
    return True, "決まりのとおり"


if __name__ == "__main__":
    serve(allowed, int(sys.argv[1]) if len(sys.argv) > 1 else 0)
