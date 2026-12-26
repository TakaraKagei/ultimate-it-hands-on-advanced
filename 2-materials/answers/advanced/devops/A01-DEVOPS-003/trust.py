"""A01-DEVOPS-003-H2 の模範解答：信頼ポリシーで、そのトークンがロールを使えるかを判定する。漏れたときの危うさも計算する。"""

import re

HOST = "token.actions.githubusercontent.com"


def like(pattern, value):
    """StringLike：* は 0 文字以上、? は 1 文字。大文字と小文字は区別する。"""
    rx = "".join(".*" if ch == "*" else "." if ch == "?" else re.escape(ch) for ch in pattern)
    return re.fullmatch(rx, value, re.S) is not None


def cond_ok(op, key, values, claims):
    """1つの演算子・キー。値のどれかに合えば True（OR）。キーの claim がなければ False。"""
    if not key.startswith(HOST + ":"):
        return False
    claim = claims.get(key.split(":", 1)[1])
    if claim is None:
        return False
    values = values if isinstance(values, list) else [values]
    if op == "StringEquals":
        return any(claim == v for v in values)
    if op == "StringLike":
        return any(like(v, claim) for v in values)
    raise ValueError(op)


def can_assume(policy, claims):
    """Allow の文のどれかで、Federated が GitHub の発行者・アクションが AssumeRoleWithWebIdentity・条件が全部（AND）合えば True。"""
    for st in policy["Statement"]:
        if st.get("Effect") != "Allow":
            continue
        if not str(st.get("Principal", {}).get("Federated", "")).endswith("oidc-provider/" + HOST):
            continue
        acts = st.get("Action")
        if "sts:AssumeRoleWithWebIdentity" not in (acts if isinstance(acts, list) else [acts]):
            continue
        conds = st.get("Condition", {})
        if all(cond_ok(op, k, v, claims) for op, kv in conds.items() for k, v in kv.items()):
            return True
    return False


def warnings(policy):
    """信頼ポリシーの危ないところ（並びは決まった順）：
    no_aud（aud を確かめない）・no_sub（sub を確かめない）・sub_any_repo（sub が repo:* のように、どのリポジトリにも合う）。"""
    keys = {}
    for st in policy["Statement"]:
        for op, kv in st.get("Condition", {}).items():
            for k, v in kv.items():
                keys.setdefault(k, []).extend(v if isinstance(v, list) else [v])
    out = []
    if HOST + ":aud" not in keys:
        out.append("no_aud")
    subs = keys.get(HOST + ":sub")
    if not subs:
        out.append("no_sub")
    elif any(like(s, "repo:someone-else/any:ref:refs/heads/main") for s in subs):
        out.append("sub_any_repo")
    return out


def exposure_hours(leak_at, expires_at=None, rotate_every=None, created_at=0, revoked_at=None):
    """漏れた鍵（トークン）が使える時間（時間）。次のうち、いちばん早い時刻まで：
    期限 expires_at・次の作り直し（created_at から rotate_every ごと）・取り消し revoked_at。どれもなければ None（ずっと）。"""
    ends = []
    if expires_at is not None:
        ends.append(expires_at)
    if rotate_every:
        k = (leak_at - created_at) // rotate_every + 1
        ends.append(created_at + k * rotate_every)
    if revoked_at is not None:
        ends.append(revoked_at)
    if not ends:
        return None
    return max(0, min(ends) - leak_at)
