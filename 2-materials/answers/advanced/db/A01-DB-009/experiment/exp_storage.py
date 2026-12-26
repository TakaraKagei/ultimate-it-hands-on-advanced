"""ホストで動かす：模範解答の wal.py・lsm.py を作業フォルダに一時的に写し、bench.py --pg を流して storage.json を作る。

    python 1-workspace/07-db/pg.py start
    python 2-materials/answers/advanced/db/A01-DB-009/experiment/exp_storage.py
"""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WS = HERE.parents[5] / "1-workspace"
LESSON = WS / "07-db/09-storage"
copied = []
for f in ("wal.py", "lsm.py"):
    if not (LESSON / f).exists():
        shutil.copy(HERE.parent / f, LESSON / f)
        copied.append(LESSON / f)
try:
    subprocess.run([sys.executable, "07-db/09-storage/tools/bench.py", "--pg"], cwd=WS, check=True)
finally:
    for p in copied:
        p.unlink()
shutil.copy(LESSON / "out/storage.json", HERE / "storage.json")
print("storage.json を書きました")
