"""ホストで動かす：kube_lab.py を流し、結果を kube.json に写す（手元の python:3.14-slim だけを使う）。"""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WS = HERE.parents[5] / "1-workspace"
subprocess.run([sys.executable, "08-virt/04-controller/tools/kube_lab.py"], cwd=WS, check=True)
shutil.copy(WS / "08-virt/04-controller/out/kube.json", HERE / "kube.json")
print("kube.json を書きました")
