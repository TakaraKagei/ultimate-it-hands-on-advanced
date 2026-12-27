"""公式の SDK のクライアントで、自分のサーバーと SDK のサーバーにつなぎ、同じことを頼んで比べる。

    uv run --with mcp==2.4.1 python 15-aidev/03-mcp/tools/probe.py
"""

import asyncio
import json
import sys
import time
from pathlib import Path

from mcp import Client
from mcp.client.stdio import StdioServerParameters

L = Path(__file__).resolve().parent.parent
OUT = L / "out"
OUT.mkdir(exist_ok=True)
CASES = [
    ("get_item", {"item_id": "c1", "store": 7}),
    ("search_stock", {"query": "ケーキ", "limit": 3}),
    ("search_stock", {"store": 7, "limit": 2}),
    ("get_item", {"item_id": "c1", "store": "7"}),
    ("get_item", {"item_id": "c9", "store": 7}),
    ("search_stock", {"store": 99}),
    ("delete_all", {}),
]


async def run(label, script):
    wire = OUT / f"wire-{label}.log"
    wire.unlink(missing_ok=True)
    params = StdioServerParameters(command=sys.executable, args=[str(L / "tools" / "tap.py"), str(wire), sys.executable, str(script)])
    res = {"label": label, "calls": []}
    t0 = time.perf_counter()
    async with Client(params) as c:
        res["connect_ms"] = round((time.perf_counter() - t0) * 1000)
        tools = await c.list_tools()
        res["tools"] = [t.name for t in tools.tools]
        for name, args in CASES:
            t = time.perf_counter()
            try:
                r = await c.call_tool(name, args)
                text = r.content[0].text if r.content else ""
                row = {"name": name, "args": args, "is_error": r.is_error, "text": text[:160]}
                if not r.is_error:
                    data = json.loads(text)
                    row["summary"] = f"items {len(data['items'])} 件" if "items" in data else f"{data['name']} 在庫 {data['qty']}"
            except Exception as e:
                row = {"name": name, "args": args, "raised": f"{type(e).__name__}: {e}"[:160]}
            row["ms"] = round((time.perf_counter() - t) * 1000, 1)
            res["calls"].append(row)
    res["lines"] = len(wire.read_text(encoding="utf-8").splitlines())
    return res


async def main():
    out = [await run("mine", L / "mcp_server.py"), await run("sdk", L / "tools" / "sdk_server.py")]
    for r in out:
        print(f"\n== {r['label']}：つなぐまで {r['connect_ms']} ミリ秒、道具 {r['tools']}、やり取り {r['lines']} 行")
        for c in r["calls"]:
            what = c.get("raised") or (("エラー " if c["is_error"] else "") + c["text"])
            print(f"  {c['name']} {json.dumps(c['args'], ensure_ascii=False)} → {what[:110]}（{c['ms']} ms）")
    (OUT / "probe.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))


asyncio.run(main())
