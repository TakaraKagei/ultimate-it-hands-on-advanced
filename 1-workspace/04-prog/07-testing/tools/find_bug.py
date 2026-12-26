"""あなたの proptest.py で、points.redeem の性質をためす（作業フォルダの .venv で動かす）。

    python 04-prog/07-testing/tools/find_bug.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent)]
import points  # noqa: E402
import proptest as pt  # noqa: E402


def never_negative(balance, use, total):
    used, b, t = points.redeem(balance, use, total)
    return b >= 0 and t >= 0 and used % 100 == 0


f = pt.check(never_negative, pt.integers(0, 3000), pt.integers(0, 3000), pt.integers(0, 5000))
if f is None:
    print("200回ためして、性質は崩れなかった")
else:
    print(f"崩れた例（{f.tries}回目に見つけ、{f.shrinks}回小さくした）：redeem{f.args}")
    print("  結果：", points.redeem(*f.args))
