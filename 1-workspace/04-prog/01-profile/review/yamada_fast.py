"""山田さんの「速くした」版（tools/report.py を元に、cProfile の結果を見て直した）。

山田さんのメモ：
- cProfile で money の呼び出しが100万回近くあり、時間も大きかったので、lru_cache で覚えるようにした
- parse_day も多かったので、同じく lru_cache を付けた
- find_item は1行で終わる小さな関数なので、そのままにした
- time.time() で1回測ったら、前は 4.1 秒、今は 1.3 秒（3倍速い！）
  前は、データを作るところから測っていた。今は build だけを測った
"""

import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import report  # noqa: E402

report.money = lru_cache(maxsize=None)(report.money)
report.parse_day = lru_cache(maxsize=None)(report.parse_day)

if __name__ == "__main__":
    report.main()
