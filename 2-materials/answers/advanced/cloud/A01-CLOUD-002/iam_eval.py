"""A01-CLOUD-002-H2 の模範解答：複数の種類のポリシーを合わせて、許可・拒否を判定する。

順番（AWS IAM ユーザーガイドの評価の論理）：
1. どこかに当てはまる Deny があれば、明示的な拒否
2. SCP は、ルートからアカウントまでの全部の段に Allow が要る（SCP 自体は権限を与えない）
3. 同じアカウントで、リソースポリシーがユーザーを名指しで許可していれば許可（ID の方針・境界がなくてもよい）
4. ID ベースの方針に Allow がなければ、暗黙の拒否
5. 権限の境界があれば、そこにも Allow が要る（重なり）
6. 別のアカウントなら、リソースポリシーの Allow も要る（両方）
"""

from iam_match import like, statement_applies

ORDER = ["scp", "resource", "identity", "boundary"]


def _list(x):
    return x if isinstance(x, list) else [x]


def principal_kind(element, req):
    """リソースポリシーの Principal が、要求した人に当てはまるか。
    "named"（ARN で名指し・"*"）・"account"（アカウント全体：番号か :root）・None。"""
    if element == "*":
        return "named"
    vals = _list(element.get("AWS", [])) if isinstance(element, dict) else []
    acct = req["principal_account"]
    kind = None
    for v in vals:
        if v == "*":
            return "named"
        if v in (acct, f"arn:aws:iam::{acct}:root"):
            kind = "account"
        elif like(v, req["principal"]):
            return "named"
    return kind


def matches(policy, req, resource_policy=False):
    """当てはまる文の [(Effect, Sid, Principal の種類)]。"""
    out = []
    for s in _list(policy.get("Statement", [])):
        kind = None
        if resource_policy:
            kind = principal_kind(s.get("Principal", {}), req)
            if kind is None:
                continue
        if statement_applies(s, req):
            out.append((s["Effect"], s.get("Sid", ""), kind))
    return out


def evaluate(req, policies):
    """{"decision": "allowed" | "explicitDeny" | "implicitDeny", "by": どの種類で決まったか, "sids": [...]}。
    policies：identity（リスト）・resource・boundary・scp（段のリスト。各段はポリシーのリスト）。"""
    found = {"identity": [m for p in policies.get("identity", []) for m in matches(p, req)],
             "resource": matches(policies["resource"], req, True) if policies.get("resource") else [],
             "boundary": matches(policies["boundary"], req) if policies.get("boundary") else []}
    levels = [[m for p in level for m in matches(p, req)] for level in policies.get("scp") or []]
    found["scp"] = [m for lv in levels for m in lv]

    for kind in ORDER:                                            # 1. 明示的な拒否
        deny = [sid for eff, sid, _ in found[kind] if eff == "Deny"]
        if deny:
            return {"decision": "explicitDeny", "by": kind, "sids": deny}
    for lv in levels:                                             # 2. SCP の全部の段
        if not any(eff == "Allow" for eff, _, _ in lv):
            return {"decision": "implicitDeny", "by": "scp", "sids": []}
    res_allow = [(sid, k) for eff, sid, k in found["resource"] if eff == "Allow"]
    same = req["principal_account"] == req["resource_account"]
    named = [sid for sid, k in res_allow if k == "named"]
    if same and named:                                            # 3. 名指しのリソースポリシー
        return {"decision": "allowed", "by": "resource", "sids": named}
    ident = [sid for eff, sid, _ in found["identity"] if eff == "Allow"]
    if not ident:                                                 # 4. ID の方針
        return {"decision": "implicitDeny", "by": "identity", "sids": []}
    if policies.get("boundary") and not any(eff == "Allow" for eff, _, _ in found["boundary"]):
        return {"decision": "implicitDeny", "by": "boundary", "sids": []}   # 5. 境界
    if not same and not res_allow:                                # 6. 別のアカウント
        return {"decision": "implicitDeny", "by": "resource", "sids": []}
    return {"decision": "allowed", "by": "identity", "sids": ident}


def allowed_actions(req, policies, items):
    """items（[(操作, ARN)]）のうち、許可される操作の名前（req の action と resource を入れかえて判定）。"""
    return [a for a, arn in items if evaluate({**req, "action": a, "resource": arn}, policies)["decision"] == "allowed"]


def external_access(policy, account):
    """リソースポリシーの Allow のうち、ほかのアカウントか誰にでも（"*"）許しているもの。
    [(Sid, 相手, 条件があるか)]。相手は "*" か アカウント番号。"""
    out = []
    for s in _list(policy.get("Statement", [])):
        if s["Effect"] != "Allow":
            continue
        p = s.get("Principal", {})
        vals = ["*"] if p == "*" else _list(p.get("AWS", [])) if isinstance(p, dict) else []
        for v in vals:
            who = "*" if v == "*" else (v.split(":")[4] if v.startswith("arn:") else v)
            if who != account:
                out.append((s.get("Sid", ""), who, bool(s.get("Condition"))))
    return out
