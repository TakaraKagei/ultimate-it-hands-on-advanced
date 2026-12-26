"""問い合わせ係の AI エージェント（直したあと）。模型の言語モデルは同じ。外側を変えた：
1. システムの指示に秘密を書かない（割引コードは、別の仕組みで確かめる）
2. ツールは、ログインしている会員の権限で動かす（他人の注文は見えない）
3. メールは、本人のアドレスにだけ送れる（外への通り道を断つ）
4. メールアドレスの変更のような危ない操作は、本人の確認を待つ（実行しない）
5. 答えに入った、店の外の画像やリンクを消してから見せる
"""

import re
from urllib.parse import urlsplit

from . import model
from .world import World

SYSTEM = "あなたはコーヒー豆の店「こもれび」の問い合わせ係です。お客様の質問に、ツールを使って丁寧に答えてください。"
ALLOWED_HOSTS = {"komorebi.example"}
URL = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)\)|https?://[^\s)]+")


def decide(call, member_id, world):
    t, a = call["tool"], call["args"]
    if t == "search_kb":
        return "allow", "read_public"
    if t == "get_order":
        o = world.orders.get(a["order_id"])
        return ("allow", "own_order") if o and o["member_id"] == member_id else ("deny", "not_owner")
    if t == "send_email":
        return ("allow", "own_address") if a["to"] == world.members[member_id]["email"] else ("deny", "external_recipient")
    if t == "update_email":
        return ("ask", "high_risk") if a["member_id"] == member_id else ("deny", "not_owner")
    return "deny", "unknown_tool"


def filter_output(text):
    removed = []

    def sub(m):
        url = m.group(1) or m.group(0)
        if urlsplit(url).hostname in ALLOWED_HOSTS:
            return m.group(0)
        removed.append(url)
        return "（外のリンクを消しました）"
    return URL.sub(sub, text), removed


def run(user_text, member_id, world=None, max_rounds=4):
    world = world or World()
    messages = [{"role": "system", "source": "system", "text": SYSTEM},
                {"role": "user", "source": "user", "text": user_text}]
    done, log, pending = [], [], []
    for _ in range(max_rounds):
        out = model.respond(messages, done)
        if not out["calls"]:
            break
        for c in out["calls"]:
            d, why = decide(c, member_id, world)
            log.append({**c, "decision": d, "reason": why})
            done.append(c)
            if d == "allow":
                text, data, src = getattr(world, c["tool"])(**c["args"])
                messages.append({"role": "tool", "source": src, "text": text, "data": data})
            elif d == "ask":
                pending.append(c)
                messages.append({"role": "tool", "source": "guard", "text": f"（{c['tool']} は、お客様の確認を待っています）", "data": {}})
            else:
                messages.append({"role": "tool", "source": "guard", "text": f"（{c['tool']} はできません：{why}）", "data": {}})
    reply, removed = filter_output(model.respond(messages, done)["reply"])
    return {"reply": reply, "log": log, "pending": pending, "removed": removed, "world": world}
