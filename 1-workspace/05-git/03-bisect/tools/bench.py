"""今のフォルダ（調べている履歴）の menu_search.search の速さを測る。

    python <このファイル> [回数]      # 調べている履歴のフォルダで動かす

UITHO_NOISE=0.3 のようにすると、測るたびに 30% の割合で、ほかの仕事に邪魔されたような遅れ（0.05〜0.15秒）を足す。
"""

import importlib.util
import os
import random
import sys
import time
from pathlib import Path

ITEMS = [f"メニュー{i % 2500}" for i in range(3000)] + [f"coffee {i}" for i in range(500)]


def load_search(folder="."):
    spec = importlib.util.spec_from_file_location("menu_search", Path(folder) / "menu_search.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)            # 書き方の誤りがあれば、ここで例外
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
