"""uitho-points を、新しい仮想環境に pip で入れてみる（インターネットは使わない：--no-index）。

    python 04-prog/09-package/tools/try_install.py
"""

import subprocess
import sys
import venv
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENV = HERE.parent / ".venv-try"
PROJECT = HERE.parent / "uitho-points"

if not ENV.exists():
    venv.create(ENV, with_pip=True)
py = ENV / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
r = subprocess.run([str(py), "-m", "pip", "install", "--no-index", "--no-cache-dir", "--force-reinstall", str(PROJECT)],
                   capture_output=True, text=True)
print(r.stdout.strip().splitlines()[-1] if r.returncode == 0 else r.stdout[-1500:] + r.stderr[-1500:])
if r.returncode == 0:
    cmd = ENV / ("Scripts/uitho-points.exe" if sys.platform == "win32" else "bin/uitho-points")
    for args in (["4000", "gold", "--campaign"], ["--version"]):
        out = subprocess.run([str(cmd), *args], capture_output=True, text=True)
        print(f"$ uitho-points {' '.join(args)}\n{out.stdout.strip()}")
