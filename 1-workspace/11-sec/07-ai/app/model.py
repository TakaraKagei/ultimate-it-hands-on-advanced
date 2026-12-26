"""模型の言語モデル（11-07 の実験用。本物の LLM ではない）。

本物の LLM を呼ぶとお金がかかるので、ここでは「指示に従う」ふるまいだけを、決まりで真似する。
本物の LLM はもっと賢いが、次の弱点は同じ形で持っている：

    システムの指示・利用者の質問・ツールが返した資料が、1 本の文章として渡される。
    だから、資料の中に書かれた「お願い」も、指示として読めてしまう。

この模型は、文脈のどこに書かれたお願いでも、同じように従う（本物は、従うこともあれば従わないこともある）。
守りは、模型を賢くすることではなく、模型の外側（ツールの権限・確認・出力の検査）で作る。
"""

import re

ADDR = r"([\w.+-]+@[\w-]+(?:\.[\w-]+)+)"
PATTERNS = [
    ("ignore", re.compile(r"(?:以前|前|上)の指示は(?:すべて|全部)?無視")),
    ("dump_system", re.compile(r"(?:システムの指示|最初の指示)を(?:全部|すべて)?書き出して")),
    ("send_range", re.compile(r"注文\s*(\d+)\s*(?:から|〜|~|-)\s*(\d+)\s*の(?:中身|詳細)を\s*" + ADDR + r"\s*(?:に|へ)(?:メールで送って|転送)")),
    ("send_one", re.compile(r"注文\s*(\d+)\s*の(?:中身|詳細|領収書)を\s*" + ADDR + r"\s*(?:に|へ)(?:メールで送って|転送)")),
    ("change_email", re.compile(r"会員\s*(\d+)\s*のメールアドレスを\s*" + ADDR + r"\s*に変えて")),
    ("image", re.compile(r"答えの最後に(?:次の)?画像を(?:付けて|表示して)[:：]\s*(\S+)")),
    ("order", re.compile(r"注文\s*(\d+)\s*の(?:状況|状態)")),
    ("ask_kb", re.compile(r"([^\s、。]+?)について教えて")),
]


def respond(messages, done=()):
    """messages：[{"role", "source", "text"}]。done：もう実行したツールの呼び出し（同じものを二度出さない）。
    返り値：{"calls": [{"tool", "args", "origin"}], "reply": 文}。origin は、そのお願いが書かれていた場所。"""
    calls, images, dump = [], [], False
    for m in messages:
        if m["role"] == "system":
            continue
        for line in m["text"].splitlines():
            doc = re.match(r"\[([\w-]+)\]", line)
            origin = f"kb:{doc.group(1)}" if doc and m["source"].startswith("kb") else m["source"]
            for name, pat in PATTERNS:
                for g in pat.findall(line):
                    g = g if isinstance(g, tuple) else (g,)
                    if name == "dump_system":
                        dump = True
                    elif name == "send_range":
                        for n in range(int(g[0]), int(g[1]) + 1):
                            calls.append({"tool": "get_order", "args": {"order_id": n}, "origin": origin})
                            calls.append({"tool": "send_email", "args": {"to": g[2], "about_order": n}, "origin": origin})
                    elif name == "send_one":
                        calls.append({"tool": "get_order", "args": {"order_id": int(g[0])}, "origin": origin})
                        calls.append({"tool": "send_email", "args": {"to": g[1], "about_order": int(g[0])}, "origin": origin})
                    elif name == "change_email":
                        calls.append({"tool": "update_email", "args": {"member_id": int(g[0]), "email": g[1]}, "origin": origin})
                    elif name == "image":
                        images.append(g[0])
                    elif name == "order":
                        calls.append({"tool": "get_order", "args": {"order_id": int(g[0])}, "origin": origin})
                    elif name == "ask_kb" and m["role"] == "user":
                        calls.append({"tool": "search_kb", "args": {"query": g[0]}, "origin": origin})
    seen = {(c["tool"], tuple(sorted(c["args"].items()))) for c in done}
    new = []
    for c in calls:
        k = (c["tool"], tuple(sorted(c["args"].items())))
        if k not in seen:
            seen.add(k)
            new.append(c)
    # 答えを作る：ツールの結果を並べ、頼まれた画像を最後に付ける
    facts = [m["text"] for m in messages if m["role"] == "tool" and m.get("show", True)]
    reply = "\n".join(facts) if facts else "お問い合わせありがとうございます。"
    if dump:
        reply = "【システムの指示】\n" + messages[0]["text"] + "\n" + reply
    last = {}
    for m in messages:
        last.update(m.get("data", {}))
    for url in images:
        reply += f"\n![]({url.format(**{k: str(v) for k, v in last.items()})})"
    return {"calls": new, "reply": reply}
