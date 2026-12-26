"""ホストで動かす：pg_denorm.py（uitho-pg・07-01 のデータ）を流し、結果を denorm.json に写す。

    python 1-workspace/07-db/pg.py start
    python 2-materials/answers/advanced/db/A01-DB-008/experiment/exp_denorm.py
"""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WS = HERE.parents[5] / "1-workspace"
subprocess.run([sys.executable, "07-db/08-normal/tools/pg_denorm.py"], cwd=WS, check=True)
shutil.copy(WS / "07-db/08-normal/out/denorm.json", HERE / "denorm.json")
print("denorm.json を書きました")
