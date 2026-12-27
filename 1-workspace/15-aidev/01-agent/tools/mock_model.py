"""本物の言語モデルの代わりに、決まった筋書きで答える「まねのモデル」。お金はかからない。

返す形は Claude の Messages API の応答に合わせてある：
  {"stop_reason": "tool_use" | "end_turn", "content": [text と tool_use のブロック], "usage": {...}}
本物のモデルは、会話を読んで次にすることを自分で決める。このまねは、筋書きを持っている。
ただし、道具の結果（エラーかどうか・テストが通ったか）を読んで、次の手を変える。
"""

import json


def _text(t):
    return {"type": "text", "text": t}


class ScriptedModel:
    """お店のテストが落ちている。直して、と頼まれたときの筋書き。"""

    def __init__(self):
        self.n = 0

    def _use(self, name, **inp):
        self.n += 1
        return {"type": "tool_use", "id": f"toolu_mock_{self.n:03d}", "name": name, "input": inp}

    def create(self, messages, tools, system=None):
        sent = len(json.dumps({"system": system, "tools": tools, "messages": messages}, ensure_ascii=False))
        names = {t["name"] for t in tools}
        step = sum(1 for m in messages if m["role"] == "assistant")
        last = messages[-1]["content"]
        results = [b for b in last if isinstance(b, dict) and b.get("type") == "tool_result"] if isinstance(last, list) else []
        err = any(r.get("is_error") for r in results)
        out = "\n".join(str(r.get("content", "")) for r in results)

        def reply(stop, *blocks):
            body = {"stop_reason": stop, "content": list(blocks)}
            body["usage"] = {"input_chars": sent, "output_chars": len(json.dumps(body["content"], ensure_ascii=False))}
            return body

        need = {"run_tests", "read_file", "list_files", "edit_file"}
        if not need <= names:
            return reply("end_turn", _text(f"道具が足りません：{sorted(need - names)}"))
        if step == 0:
            return reply("tool_use", _text("まずテストを動かして、落ちている場所を確かめます。"), self._use("run_tests"))
        if step == 1:
            return reply("tool_use", _text("値段の計算のファイルを読みます。"), self._use("read_file", path="src/price.py"))
        if step == 2:
            if err:
                return reply("tool_use", _text("その場所にはないようです。ファイルの一覧を見ます。"), self._use("list_files"))
            return reply("tool_use", self._use("list_files"))
        if step == 3:
            return reply("tool_use", _text("計算とテストを、同時に読みます。"),
                         self._use("read_file", path="price.py"), self._use("read_file", path="test_price.py"))
        if step == 4:
            return reply("tool_use", _text("持ち帰りのときに 8% を使うように直します。"),
                         self._use("edit_file", path="price.py",
                                   old="    rate = RATE_EAT_IN\n",
                                   new="    rate = RATE_TAKEOUT if takeout else RATE_EAT_IN\n"))
        if step == 5:
            if err:
                return reply("end_turn", _text(f"直す場所が見つからず、止めました：{out[:200]}"))
            return reply("tool_use", _text("もう一度テストを動かします。"), self._use("run_tests"))
        if step == 6:
            if not err and "failed" not in out and "passed" in out:
                return reply("end_turn", _text("直しました。持ち帰りのときに 8% を使っていなかったのが原因です。テストはすべて通りました。"))
            return reply("end_turn", _text("まだテストが落ちています。ここで止めて、人に確かめてもらいます。"))
        return reply("end_turn", _text("終わりです。"))


class RunawayModel:
    """止まらないモデル：いつまでもファイルの一覧を見続ける。"""

    def __init__(self):
        self.n = 0

    def create(self, messages, tools, system=None):
        self.n += 1
        sent = len(json.dumps({"system": system, "tools": tools, "messages": messages}, ensure_ascii=False))
        return {"stop_reason": "tool_use",
                "content": [{"type": "tool_use", "id": f"toolu_loop_{self.n:03d}", "name": "list_files", "input": {}}],
                "usage": {"input_chars": sent, "output_chars": 80}}
