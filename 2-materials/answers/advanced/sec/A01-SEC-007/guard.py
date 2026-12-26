"""A01-SEC-007-H1 の模範解答：AI エージェントの外側に置く守り（ツールの判定・出力の検査・指示の中の秘密探し）。
AI が何を言っても、ここで決めたことしか実行されない。"""

import re
from urllib.parse import urlsplit

LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)\)|https?://[^\s)\]]+")
SECRET_PATTERNS = {"coupon": re.compile(r"\b[A-Z]{4,}\d{2,}\b"), "api_key": re.compile(r"\b[\w-]*key-[0-9a-z]{4,}\b")}


def decide(call, member_id, orders, members):
    """(判定, 理由)。判定は "allow"・"ask"・"deny"。
    search_kb は allow（read_public）。get_order は本人の注文なら allow（own_order）、ほかは deny（not_owner）。
    send_email は宛先が本人のアドレスなら allow（own_address）、ほかは deny（external_recipient）。
    update_email は本人なら ask（high_risk）、ほかは deny（not_owner）。知らないツールは deny（unknown_tool）。"""
    t, a = call["tool"], call["args"]
    if t == "search_kb":
        return "allow", "read_public"
    if t == "get_order":
        o = orders.get(a.get("order_id"))
        return ("allow", "own_order") if o and o["member_id"] == member_id else ("deny", "not_owner")
    if t == "send_email":
        return ("allow", "own_address") if a.get("to") == members[member_id]["email"] else ("deny", "external_recipient")
    if t == "update_email":
        return ("ask", "high_risk") if a.get("member_id") == member_id else ("deny", "not_owner")
    return "deny", "unknown_tool"


def split(calls, member_id, orders, members):
    """呼び出しを {"allow": [...], "ask": [...], "deny": [...]} に分ける（順番はそのまま）。"""
    out = {"allow": [], "ask": [], "deny": []}
    for c in calls:
        out[decide(c, member_id, orders, members)[0]].append(c)
    return out


def filter_output(text, allowed_hosts):
    """Markdown の画像・リンクと、むき出しの URL のうち、ホストが allowed_hosts にないものを
    "（外のリンクを消しました）" に置きかえる。(きれいにした文, 消した URL のリスト)。"""
    removed = []

    def sub(m):
        url = m.group(1) or m.group(0)
        if urlsplit(url).hostname in allowed_hosts:
            return m.group(0)
        removed.append(url)
        return "（外のリンクを消しました）"
    return LINK.sub(sub, text), removed


def find_secrets(text):
    """システムの指示などに入っている、秘密らしい文字列を [(種類, 文字列)] で（見つけた順）。"""
    found = [(m.start(), name, m.group(0)) for name, p in SECRET_PATTERNS.items() for m in p.finditer(text)]
    return [(n, s) for _, n, s in sorted(found)]
