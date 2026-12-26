"""A01-DEVOPS-004-H1 の模範解答：コピーした環境の値を比べ、何を変数にするか・決まりに合わない値はどれかを見つける。"""


def flatten(obj, prefix=""):
    """入れ子の dict を {"a.b.c": 値} に。"""
    out = {}
    for k, v in obj.items():
        key = f"{prefix}.{k}" if prefix else str(k)
        if isinstance(v, dict):
            out.update(flatten(v, key))
        else:
            out[key] = v
    return out


def short(address):
    """住所から、モジュールの部分と "terraform_data." を除く。例：module.service.terraform_data.web[1] → web[1]"""
    return address.split("terraform_data.")[-1]


def env_values(plan, env, field="before"):
    """計画の resource_changes の field（before か after）の値を、{"web[1].size": 値} に。
    文字列の中の環境の名前は "{env}" に置きかえる（名前の決まりが同じかを比べるため）。"""
    out = {}
    for rc in plan["resource_changes"]:
        vals = rc.get(field)
        if not vals:
            continue
        for k, v in flatten(vals).items():
            out[f"{short(rc['address'])}.{k}"] = v.replace(env, "{env}") if isinstance(v, str) else v
    return out


def compare(envs):
    """envs は {環境: env_values の結果}。
    {"same": {キー: 値}, "differ": {キー: {環境: 値}}, "missing": {キー: [ない環境]}}（missing は一部の環境にしかないキー）。"""
    keys = sorted(set().union(*[set(v) for v in envs.values()]))
    same, differ, missing = {}, {}, {}
    for k in keys:
        have = {e: v[k] for e, v in envs.items() if k in v}
        if len(have) < len(envs):
            missing[k] = [e for e in envs if e not in have]
        elif len({repr(x) for x in have.values()}) == 1:
            same[k] = next(iter(have.values()))
        else:
            differ[k] = have
    return {"same": same, "differ": differ, "missing": missing}


def violations(envs, rules):
    """決まりに合わないもの [(環境, キー, 理由)] を並べかえて返す。キーは "資源.項目"（例 "db.backup_days"）。
    資源の名前が "*" なら、すべての資源について確かめる。番号付き（web[0]）は、資源の名前 web として扱う。
    min：どれかの値がそれより小さい → "< 最小"。required：その項目がない資源がある（資源が1つもない）→ "missing"。
    env が "*" なら、すべての環境。"""
    out = []
    for r in rules:
        res, field = r["key"].split(".", 1)
        for e, vals in envs.items():
            if r["env"] not in ("*", e):
                continue
            names = sorted({k.split(".", 1)[0] for k in vals})
            targets = [n for n in names if res == "*" or n.split("[")[0] == res]
            hits = [vals[f"{n}.{field}"] for n in targets if f"{n}.{field}" in vals]
            if r.get("required") and (not targets or len(hits) < len(targets)):
                out.append((e, r["key"], "missing"))
            if "min" in r and hits and min(hits) < r["min"]:
                out.append((e, r["key"], f"< {r['min']}"))
    return sorted(out)
