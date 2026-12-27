"""自分の vdom.py で、メニューの並べかえの差分を数える。

    python 06-web/07-components/tools/vdom_bench.py
"""

import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import vdom  # noqa: E402

N = 100
items = [{"id": f"c{i:03d}", "name": f"メニュー {i}"} for i in range(N)]


def menu(rows, keyed):
    return vdom.h("ul", {}, [vdom.h("li", {"key": r["id"]} if keyed else {}, r["name"]) for r in rows])


cases = {
    "最後の 1 つを先頭へ": items[-1:] + items[:-1],
    "先頭の 1 つを消す": items[1:],
    "真ん中に 1 つ足す": items[:50] + [{"id": "new", "name": "新メニュー"}] + items[50:],
    "全部を逆の順に": items[::-1],
}
out = {}
print(f"メニュー {N} 行の並べかえで、画面に出す操作の数")
for title, rows in cases.items():
    res = {}
    for keyed in (True, False):
        ops = vdom.diff(menu(items, keyed), menu(rows, keyed))
        res["keyed" if keyed else "index"] = vdom.count(ops)
    out[title] = res
    fmt = lambda c: "、".join(f"{k} {v}" for k, v in sorted(c.items())) or "なし"
    print(f"  {title:<12} key あり：{fmt(res['keyed'])}　／　key なし：{fmt(res['index'])}")

# key がないと、位置で要素を使い回す。チェックの印（画面の中の状態）は位置に残る
checked_index = 0
rows = cases["最後の 1 つを先頭へ"]
print(f"\n1 行目（{items[0]['name']}）にチェックを付けてから、最後の 1 つを先頭へ動かすと：")
print(f"  key あり：チェックは {items[0]['name']} と一緒に動く（要素ごと動かすため）")
print(f"  key なし：1 行目の要素は文字だけ書きかえられ、チェックは {rows[checked_index]['name']} に付いて見える")
(L / "out").mkdir(exist_ok=True)
(L / "out" / "vdom.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
