"""あなたの deps.py で、パッケージの依存を調べる。

    python 04-prog/08-design/tools/inspect_deps.py <root> <package> [上の層 ... 下の層]
    例：python 04-prog/08-design/tools/inspect_deps.py 04-prog/08-design tangled
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import deps  # noqa: E402

root, package, *layers = sys.argv[1:]
g = deps.scan(Path(root), package)
print(f"モジュール {len(g.modules)} 個、import {len(g.edges)} 本")
for e in g.edges:
    print(f"  {e.src} → {e.dst}（{e.line}行{'・関数の中' if e.lazy else ''}）")
print("循環：", deps.cycles(g) or "なし")
if layers:
    bad = deps.check_layers(g, layers)
    print(f"層の違反：{len(bad)} 件")
    for e in bad:
        print(f"  {e.src} → {e.dst}（{e.line}行{'・関数の中' if e.lazy else ''}）")
print("変えたときに影響を受けうるモジュールの数 ／ 不安定さ I")
m = deps.metrics(g)
for name in sorted(g.modules):
    print(f"  {name:32} {len(deps.impact(g, name)):2}  I={m[name][2]}")
