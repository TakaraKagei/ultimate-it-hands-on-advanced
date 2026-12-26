"""ホストで動かす：compose_lab.py を流し、結果を compose.json に写す（手元の postgres:18・python:3.14-slim だけを使う）。"""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WS = HERE.parents[5] / "1-workspace"
subprocess.run([sys.executable, "08-virt/03-compose/tools/compose_lab.py"], cwd=WS, check=True)
shutil.copy(WS / "08-virt/03-compose/out/compose.json", HERE / "compose.json")
print("compose.json を書きました")
