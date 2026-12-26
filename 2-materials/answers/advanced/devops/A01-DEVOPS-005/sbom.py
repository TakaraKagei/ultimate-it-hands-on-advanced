"""A01-DEVOPS-005-H1 の模範解答：部品の一覧（SBOM）を作り、ライセンスと依存を調べる。"""

import re


def norm(name):
    """パッケージの名前を正規化する：小文字にし、-・_・. の並びを 1 つの - にする。"""
    return re.sub(r"[-_.]+", "-", name).lower()


def purl(name, version):
    return f"pkg:pypi/{norm(name)}@{version}"


def license_of(pkg, policy):
    """SPDX の ID か式。License-Expression → License が知っている ID 1 つ → 分類（classifier_map）→ "UNKNOWN" の順。
    分類が複数あれば " OR " でつなぐ（並べかえる）。"""
    if pkg.get("license_expression"):
        return pkg["license_expression"]
    known = set(policy["allow"]) | set(policy["review"]) | set(policy["deny"])
    if pkg.get("license") and pkg["license"].strip() in known:
        return pkg["license"].strip()
    ids = sorted({policy["classifier_map"][c] for c in pkg.get("classifiers", []) if c in policy["classifier_map"]})
    if ids:
        return " OR ".join(ids)
    return "UNKNOWN"


def requires(pkg, installed):
    """依存の名前（正規化）の一覧。extra の条件が付いたものと、入っていないものは除く。並べかえる。"""
    out = set()
    for r in pkg.get("requires", []):
        if "extra ==" in r.replace('extra==', 'extra =='):
            continue
        name = norm(re.split(r"[\s<>=!~;\[(]", r.strip(), maxsplit=1)[0])
        if name in installed:
            out.add(name)
    return sorted(out)


def sbom(packages, policy):
    """CycloneDX にならった形の dict。components は名前の順で、bom-ref は purl。dependencies は依存のあるものだけ。"""
    installed = {norm(p["name"]): p for p in packages}
    comps, deps = [], []
    for key in sorted(installed):
        p = installed[key]
        ref = purl(p["name"], p["version"])
        lic = license_of(p, policy)
        lic_field = [{"expression": lic}] if (" " in lic) else [{"license": {"id": lic}}]
        comps.append({"type": "library", "bom-ref": ref, "name": norm(p["name"]), "version": p["version"], "purl": ref, "licenses": lic_field})
        rq = requires(p, installed)
        if rq:
            deps.append({"ref": ref, "dependsOn": [purl(installed[r]["name"], installed[r]["version"]) for r in rq]})
    return {"bomFormat": "CycloneDX", "specVersion": "1.6", "components": comps, "dependencies": deps}


def verdict(expr, policy):
    """"allow"・"review"・"deny"。AND は全部が許されて allow、どれかが deny なら deny。
    OR はどれかが allow なら allow。知らない ID・UNKNOWN は review。かっこは使わない式だけを扱う。"""
    def one(i):
        if i in policy["allow"]:
            return "allow"
        if i in policy["deny"]:
            return "deny"
        return "review"
    rank = {"allow": 0, "review": 1, "deny": 2}
    if " OR " in expr:
        return min((verdict(x, policy) for x in expr.split(" OR ")), key=rank.get)
    if " AND " in expr:
        return max((one(x.strip()) for x in expr.split(" AND ")), key=rank.get)
    return one(expr.strip())


def who_pulls(bom, target):
    """target（名前）を、直接か間接に使っている部品の名前の一覧（並べかえる）。"""
    by_ref = {c["bom-ref"]: c["name"] for c in bom["components"]}
    users = {}
    for d in bom["dependencies"]:
        for t in d["dependsOn"]:
            users.setdefault(by_ref[t], set()).add(by_ref[d["ref"]])
    out, todo = set(), [norm(target)]
    while todo:
        for u in users.get(todo.pop(), ()):
            if u not in out:
                out.add(u)
                todo.append(u)
    return sorted(out)
