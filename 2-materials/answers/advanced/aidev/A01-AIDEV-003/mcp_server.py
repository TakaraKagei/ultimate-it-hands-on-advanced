"""A01-AIDEV-003-H2 模範解答：SDK を使わずに書く、stdio の MCP サーバー（2026-07-28 版）。

1 行に JSON-RPC のメッセージが 1 つ。標準出力には MCP のメッセージだけを書き、記録は標準エラーに書く。
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stock  # noqa: E402

PROTOCOL = "2026-07-28"
SERVER_INFO = {"name": "komorebi-stock", "version": "0.1.0"}
META = "io.modelcontextprotocol/"
CACHE = {"ttlMs": 0, "cacheScope": "private"}   # 一覧は覚えておかず、毎回聞き直してよい


def _ok(mid, result):
    return {"jsonrpc": "2.0", "id": mid, "result": {**result, "_meta": {META + "serverInfo": SERVER_INFO}}}


def _err(mid, code, message, data=None):
    e = {"code": code, "message": message}
    if data is not None:
        e["data"] = data
    return {"jsonrpc": "2.0", "id": mid, "error": e}


def handle(msg, rows):
    """メッセージ 1 つ（辞書）に対する応答（辞書）。通知（id がない）には None。"""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return _err(msg.get("id") if isinstance(msg, dict) else None, -32600, "Invalid Request")
    if "id" not in msg:
        return None
    mid, method, params = msg["id"], msg["method"], msg.get("params") or {}
    meta = params.get("_meta")
    if not isinstance(meta, dict) or META + "protocolVersion" not in meta:
        return _err(mid, -32602, "params._meta に protocolVersion がありません")
    if meta[META + "protocolVersion"] != PROTOCOL:
        return _err(mid, -32022, "Unsupported protocol version",
                    {"supported": [PROTOCOL], "requested": meta[META + "protocolVersion"]})
    if method == "server/discover":
        return _ok(mid, {"capabilities": {"tools": {}}, "supportedVersions": [PROTOCOL], "resultType": "complete", **CACHE})
    if method == "tools/list":
        return _ok(mid, {"tools": stock.TOOLS, "resultType": "complete", **CACHE})
    if method == "tools/call":
        name, args = params.get("name"), params.get("arguments", {})
        try:
            out = stock.call(rows, name, args)
        except KeyError:
            return _err(mid, -32602, f"Unknown tool: {name}")
        except (ValueError, LookupError) as e:
            return _ok(mid, {"content": [{"type": "text", "text": str(e)}], "isError": True, "resultType": "complete"})
        text = json.dumps(out, ensure_ascii=False)
        return _ok(mid, {"content": [{"type": "text", "text": text}], "structuredContent": out,
                         "isError": False, "resultType": "complete"})
    return _err(mid, -32601, "Method not found", method)


def handle_line(line, rows):
    """1 行を受け取り、返す 1 行（改行なし）か None。"""
    try:
        msg = json.loads(line)
    except json.JSONDecodeError:
        return json.dumps(_err(None, -32700, "Parse error"))
    resp = handle(msg, rows)
    return None if resp is None else json.dumps(resp, ensure_ascii=False)


def serve(stdin=sys.stdin, stdout=sys.stdout, rows=None):
    rows = rows if rows is not None else stock.load(Path(__file__).resolve().parent / "fixtures" / "stock.csv")
    for line in stdin:
        if not line.strip():
            continue
        out = handle_line(line, rows)
        if out is not None:
            stdout.write(out + "\n")
            stdout.flush()
        print(f"[komorebi-stock] {line[:80].strip()}", file=sys.stderr)


if __name__ == "__main__":
    serve()
