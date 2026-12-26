"""A01-DEVOPS-004-H2 の模範解答：terraform の計画（show -json）を読み、何が起きるかをまとめ、進めてよいかを決める。"""

KINDS = ["create", "update", "replace", "delete", "move", "no-op", "read"]


def kind(rc):
    """1つの変更の種類。["delete","create"] と ["create","delete"] は replace。
    no-op で previous_address があれば move（引っ越しだけ）。"""
    a = rc["actions"]
    if sorted(a) == ["create", "delete"]:
        return "replace"
    if a == ["no-op"] and "previous_address" in rc:
        return "move"
    return a[0]


def summary(plan):
    """{種類: 数}（KINDS のすべてのキー。数が 0 のものも）。"""
    out = {k: 0 for k in KINDS}
    for rc in plan["resource_changes"]:
        out[kind(rc)] += 1
    return out


def flatten(obj, prefix=""):
    """入れ子の dict を {"a.b": 値} に（drift.py と同じ）。"""
    out = {}
    for k, v in obj.items():
        key = f"{prefix}.{k}" if prefix else str(k)
        out.update(flatten(v, key) if isinstance(v, dict) else {key: v})
    return out


def changed_fields(rc):
    """update・replace で値が変わったキーの一覧（"a.b" の形・並べかえる）。"""
    b, a = flatten(rc.get("before") or {}), flatten(rc.get("after") or {})
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


def risky(plan, env, protected=("db",)):
    """危ない変更 [(住所, 理由)]。理由は
    destroy_protected（守るべき資源の delete か replace）・destroy_in_prod（prod での delete か replace）。"""
    out = []
    for rc in plan["resource_changes"]:
        k = kind(rc)
        if k not in ("delete", "replace"):
            continue
        name = rc["address"].split("terraform_data.")[-1].split("[")[0]
        if name in protected:
            out.append((rc["address"], "destroy_protected"))
        elif env == "prod":
            out.append((rc["address"], "destroy_in_prod"))
    return out


def gate(plan, env, protected=("db",)):
    """"block"（危ない変更がある）・"review"（create・update がある）・"auto"（move と no-op だけ）。"""
    if risky(plan, env, protected):
        return "block"
    s = summary(plan)
    if s["create"] or s["update"] or s["delete"] or s["replace"]:
        return "review"
    return "auto"


def exit_meaning(code):
    """terraform plan -detailed-exitcode の終了コードの意味："no_changes"・"error"・"changes"。"""
    return {0: "no_changes", 1: "error", 2: "changes"}[code]
