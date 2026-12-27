"""同じ道具を、公式の Python SDK（mcp 2.4.1）で書いたもの。比べるために使う。

    uv run --with mcp==2.4.1 python 15-aidev/03-mcp/tools/sdk_server.py
"""

import sys
from pathlib import Path

from mcp.server import MCPServer

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import stock  # noqa: E402

ROWS = stock.load(L / "fixtures" / "stock.csv")
mcp = MCPServer("komorebi-stock-sdk")


@mcp.tool()
def search_stock(query: str = "", store: int | None = None, limit: int = 10, cursor: str | None = None) -> dict:
    """商品名の一部と店の番号で、在庫を探す。原価は返さない。"""
    return stock.search(ROWS, query, store, limit, cursor)


@mcp.tool()
def get_item(item_id: str, store: int) -> dict:
    """商品 ID と店の番号で、1 つの商品の在庫を返す。"""
    return stock.get_item(ROWS, item_id, store)


if __name__ == "__main__":
    mcp.run()
