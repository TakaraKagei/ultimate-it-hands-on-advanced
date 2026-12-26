"""ホストで動かす：image_lab.py を流し、結果を image.json に写す（手元のイメージだけを使う。ダウンロードはしない）。"""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WS = HERE.parents[5] / "1-workspace"
subprocess.run([sys.executable, "08-virt/02-image/tools/image_lab.py"], cwd=WS, check=True)
shutil.copy(WS / "08-virt/02-image/out/image.json", HERE / "image.json")
print("image.json を書きました")
