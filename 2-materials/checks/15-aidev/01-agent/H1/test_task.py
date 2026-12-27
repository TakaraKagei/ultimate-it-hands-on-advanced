"""A01-AIDEV-001-H1 のチェック内容。"""

from dataclasses import dataclass
from typing import Callable

from helpers import load


@dataclass
class Tool:
    name: str
    description: str
    input_schema: dict
    fn: Callable


SCHEMA = {"type": "object", "properties": {"path": {"type": "string"}, "n": {"type": "integer"}},
          "required": ["path"], "additionalProperties": False}


def _tools():
    def boom(path, n=0):
        raise FileNotFoundError(f"{path} はありません")
    return {"read": Tool("read", "読む", SCHEMA, lambda path, n=0: f"中身:{path}"),
            "boom": Tool("boom", "失敗する", SCHEMA, boom)}


class Model:
    """決まった応答を順に返す。受け取った messages を記録する。"""

    def __init__(self, replies):
        self.replies, self.seen = list(replies), []

    def create(self, messages, tools, system=None):
        self.seen.append((list(messages), tools))
        r = self.replies.pop(0)
        return {**r, "usage": {"input_chars": 10 * len(messages), "output_chars": 1}}


def use(i, name, **inp):
    return {"type": "tool_use", "id": f"t{i}", "name": name, "input": inp}


def test_1_入力の検査():
    a = load("agent")
    assert a.validate(SCHEMA, {"path": "a"}) == []
    assert len(a.validate(SCHEMA, {})) == 1
    assert len(a.validate(SCHEMA, {"path": 1})) == 1
    assert len(a.validate(SCHEMA, {"path": "a", "x": 1})) == 1
    assert len(a.validate(SCHEMA, {"path": "a", "n": True})) == 1, "True は integer ではない"


def test_2_道具の説明だけを渡す():
    a = load("agent")
    specs = a.tool_specs(_tools())
    assert specs[0] == {"name": "read", "description": "読む", "input_schema": SCHEMA}


def test_3_ループと結果のまとめ方():
    a = load("agent")
    m = Model([
        {"stop_reason": "tool_use", "content": [{"type": "text", "text": "読みます"}, use(1, "read", path="a"), use(2, "boom", path="b")]},
        {"stop_reason": "end_turn", "content": [{"type": "text", "text": "終わり"}]},
    ])
    log = a.run(m, _tools(), "直して")
    assert log["stop"] == "end_turn" and log["turns"] == 2
    msgs = log["messages"]
    assert [x["role"] for x in msgs] == ["user", "assistant", "user", "assistant"]
    assert msgs[1]["content"][0] == {"type": "text", "text": "読みます"}, "応答はそのまま付け足す"
    r1, r2 = msgs[2]["content"]
    assert r1 == {"type": "tool_result", "tool_use_id": "t1", "content": "中身:a"}
    assert r2["tool_use_id"] == "t2" and r2["is_error"] is True and "b はありません" in r2["content"]
    assert len(m.seen[1][0]) == 3, "2 回目は、それまでの会話を全部送る"
    assert log["requests"] == [10, 30] and log["usage"]["input_chars"] == 40
    assert log["tool_calls"] == [("read", False), ("boom", True)]


def test_4_知らない道具と入力の誤りもエラーで返す():
    a = load("agent")
    m = Model([
        {"stop_reason": "tool_use", "content": [use(1, "shell", cmd="rm -rf /"), use(2, "read", file="a")]},
        {"stop_reason": "end_turn", "content": []},
    ])
    log = a.run(m, _tools(), "x")
    r1, r2 = log["messages"][2]["content"]
    assert r1["is_error"] and "shell" in r1["content"]
    assert r2["is_error"]


def test_5_回数の上限():
    a = load("agent")
    m = Model([{"stop_reason": "tool_use", "content": [use(i, "read", path="a")]} for i in range(10)])
    log = a.run(m, _tools(), "x", max_turns=3)
    assert log["stop"] == "max_turns" and log["turns"] == 3
