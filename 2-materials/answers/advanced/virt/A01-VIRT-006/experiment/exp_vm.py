"""ホストで動かす：vm_lab.py を流し、結果を vm.json に写す（手元の uitho-lab だけを使う）。"""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WS = HERE.parents[5] / "1-workspace"
subprocess.run([sys.executable, "08-virt/06-vm/tools/vm_lab.py"], cwd=WS, check=True)
shutil.copy(WS / "08-virt/06-vm/out/vm.json", HERE / "vm.json")
print("vm.json を書きました")
