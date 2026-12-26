"""自分の btree.py の木を、段ごとに表示する。

    python 07-db/02-btree/tools/show_tree.py [鍵の数] [max_keys] [順：sequential・random・reverse]
"""

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from btree import BPlusTree  # noqa: E402


def levels(tree):
    out, row = [], [tree.root]
    while row:
        out.append([list(n.keys) for n in row])
        row = [c for n in row if not n.leaf for c in n.children]
    return out


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    m = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    order = sys.argv[3] if len(sys.argv) > 3 else "random"
    keys = list(range(1, n + 1))
    if order == "random":
        random.Random(0).shuffle(keys)
    elif order == "reverse":
        keys.reverse()
    t = BPlusTree(m)
    for k in keys:
        t.insert(k, f"v{k}")
    for depth, row in enumerate(levels(t), 1):
        print(f"{depth}段目：" + "  ".join(str(k) for k in row))
    print(f"高さ {t.height()}・葉 {len(t.leaves())} 枚・分けた回数 {t.splits}")


if __name__ == "__main__":
    main()
