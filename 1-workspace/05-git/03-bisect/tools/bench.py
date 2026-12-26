"""今のフォルダ（調べている履歴）の menu_search.search の速さを測る。

    python <このファイル> [回数]      # 調べている履歴のフォルダで動かす

UITHO_NOISE=0.3 のようにすると、測るたびに 30% の割合で、ほかの仕事に邪魔されたような遅れ（0.05〜0.15秒）を足す。
"""

import importlib.util
import types
import os
import random
import sys
import time
from pathlib import Path

ITEMS = [f"メニュー{i % 2500}" for i in range(3000)] + [f"coffee {i}" for i in range(500)]


def load_search(folder="."):
    # __pycache__ の古い中身を使わないように、毎回ファイルを読んで実行する
    # （同じ秒のうちに、同じ大きさのファイルへ書きかわると、古い .pyc が使われることがある）
    path = Path(folder) / "menu_search.py"
    mod = types.ModuleType("menu_search")
    mod.__file__ = str(path)
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), mod.__dict__)   # 書き方の誤りがあれば、ここで例外
    return mod.search


def once(search):
    noise = float(os.environ.get("UITHO_NOISE", "0"))
    t = time.perf_counter()
    search(ITEMS, ["メニュー", "coffee"])
    if noise and random.random() < noise:
        time.sleep(random.uniform(0.05, 0.15))
    return time.perf_counter() - t


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    search = load_search()
    print(" ".join(f"{once(search):.4f}" for _ in range(n)))
