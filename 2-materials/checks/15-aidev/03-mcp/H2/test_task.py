"""A01-AIDEV-003-H2 のチェック内容。"""

import io
import json

from helpers import TARGET, load

M = {"io.modelcontextprotocol/protocolVersion": "2026-07-28", "io.modelcontextprotocol/clientInfo": {"name": "t", "version": "1"},
     "io.modelcontextprotocol/clientCapabilities": {}}


def req(i, method, **params):
    return json.dumps({"jsonrpc": "2.0", "id": i, "method": method, "params": {**params, "_meta": M}}, ensure_ascii=False)


def _rows():
    return load("stock").load(TARGET / "fixtures" / "stock.csv")


def ask(line):
    out = load("mcp_server").handle_line(line, _rows())
    return None if out is None else json.loads(out)


def test_1_最初の問い合わせと一覧():
    r = ask(req(1, "server/discover"))
    assert r["id"] == 1 and "tools" in r["result"]["capabilities"]
    assert r["result"]["supportedVersions"] == ["2026-07-28"]
    assert r["result"]["_meta"]["io.modelcontextprotocol/serverInfo"]["name"]
    r = ask(req(2, "tools/list"))
    assert [t["name"] for t in r["result"]["tools"]] == ["search_stock", "get_item"]
    assert r["result"]["ttlMs"] == 0 and r["result"]["cacheScope"] == "private"


def test_2_道具を呼ぶ():
    r = ask(req(3, "tools/call", name="get_item", arguments={"item_id": "c1", "store": 7}))["result"]
    assert r["isError"] is False and r["structuredContent"]["qty"] == 7
    assert json.loads(r["content"][0]["text"]) == r["structuredContent"]
    r = ask(req(4, "tools/call", name="get_item", arguments={"item_id": "c1", "store": "7"}))["result"]
    assert r["isError"] is True and "整数" in r["content"][0]["text"], "道具の失敗は結果の isError で返す"
    r = ask(req(5, "tools/call", name="get_item", arguments={"item_id": "c9", "store": 7}))["result"]
    assert r["isError"] is True


def test_3_決まりの誤りはJSONRPCのエラー():
    assert ask(req(6, "tools/call", name="delete_all", arguments={}))["error"]["code"] == -32602
    assert ask(req(7, "nope/x"))["error"]["code"] == -32601
    assert ask("{こわれた")["error"]["code"] == -32700 and ask("{こわれた")["id"] is None
    old = json.dumps({"jsonrpc": "2.0", "id": 8, "method": "tools/list",
                      "params": {"_meta": {**M, "io.modelcontextprotocol/protocolVersion": "2024-01-01"}}})
    e = ask(old)["error"]
    assert e["code"] == -32022 and e["data"]["supported"] == ["2026-07-28"]
    assert ask(json.dumps({"jsonrpc": "2.0", "id": 9, "method": "tools/list", "params": {}}))["error"]["code"] == -32602


def test_4_通知には答えずstdoutは1行ずつ():
    s = load("mcp_server")
    assert ask(json.dumps({"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": 1, "_meta": M}})) is None
    inp = io.StringIO(req(1, "server/discover") + "\n\n" + json.dumps({"jsonrpc": "2.0", "method": "notifications/x"}) + "\n" + req(2, "tools/list") + "\n")
    out = io.StringIO()
    s.serve(inp, out, _rows())
    lines = out.getvalue().splitlines()
    assert len(lines) == 2 and [json.loads(x)["id"] for x in lines] == [1, 2]
    assert out.getvalue().endswith("\n")
