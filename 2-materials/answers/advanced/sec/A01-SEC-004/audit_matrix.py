"""A01-SEC-004-H2 の模範解答：決まりから期待の表を作り、API で測った表と比べる。使っていない権限を見つける。"""


def expected(policy, evaluate, subjects, resources, actions):
    """{(user, action, resource_id): 許すか}。subjects は [{"id", "role", "store"}]、
    resources は {action: [リソースの辞書]}（actions の順に見る）。evaluate は H1 の関数。"""
    out = {}
    for s in subjects:
        for a in actions:
            for r in resources[a]:
                out[(s["id"], a, r["id"])] = evaluate(policy, s, a, r)[0]
    return out


def measured(rows):
    """matrix.json の rows から {(user, action, resource): status が 200 か}。"""
    return {(r["user"], r["action"], r["resource"]): r["status"] == 200 for r in rows}


def diff(exp, got):
    """{"leak": 決まりでは断るのに許した, "broken": 決まりでは許すのに断った, "missing": 片方にしかない}。
    どれもキーの名前の順のリスト。"""
    keys = set(exp) | set(got)
    return {"leak": sorted(k for k in keys if k in exp and k in got and got[k] and not exp[k]),
            "broken": sorted(k for k in keys if k in exp and k in got and exp[k] and not got[k]),
            "missing": sorted(k for k in keys if (k in exp) != (k in got))}


def by_action(keys):
    """[(user, action, resource)] を {action: 数} に。"""
    out = {}
    for _, a, _ in keys:
        out[a] = out.get(a, 0) + 1
    return dict(sorted(out.items()))


def unused_permissions(policy, log):
    """役割に書いてあるが、記録の中で、その役割のだれも一度も使っていない操作。[(役割, 操作)] を名前の順。
    "*" の役割は対象にしない。"""
    used = {(e["role"], e["action"]) for e in log}
    return sorted((role, a) for role, perms in policy["roles"].items() if "*" not in perms for a in perms
                  if (role, a) not in used)
