"""ホストで動かす：run_lab.py（名前空間・overlayfs・cgroup・docker の制限・PID 1・手作りのコンテナ）を流し、
結果を ctr.json に、チェックが使う記録を fixtures に写す。"""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WS = HERE.parents[5] / "1-workspace"
L = WS / "08-virt/01-build"
subprocess.run([sys.executable, "08-virt/01-build/tools/run_lab.py"], cwd=WS, check=True)
shutil.copy(L / "out/ctr.json", HERE / "ctr.json")
for f in ("overlay_upper.json", "cgroup_samples.json"):
    shutil.copy(L / "out" / f, L / "fixtures" / f)
print("ctr.json を書きました")
