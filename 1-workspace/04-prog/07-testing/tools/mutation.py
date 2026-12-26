"""あなたの mutate.py で、points.py を1か所ずつ変えてテストを動かす（作業フォルダの .venv で動かす）。

    python 04-prog/07-testing/tools/mutation.py review/test_points_yamada.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FOLDER = HERE.parent
sys.path[:0] = [str(FOLDER)]
import mutate  # noqa: E402

test = sys.argv[1] if len(sys.argv) > 1 else "review/test_points_yamada.py"
rep = mutate.run(FOLDER, "points.py", [sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", test])
print(f"変えたもの {rep.total} 個、テストが倒した {rep.killed} 個（{rep.score:.0%}）")
for d in rep.survived:
    print("  生き残った：", d)
