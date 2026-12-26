"""02章03の図のための実験。Linux の実験室（uitho-lab）のコンテナの中で動かす（3分ほど）。

    .venv/bin/python 2-materials/answers/advanced/os/A01-OS-003/experiment/exp_fileio.py
"""

import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]


def main():
    cmd = ["docker", "run", "--rm", "-v", f"{ROOT}:/repo:ro", "uitho-lab", "python3",
           "/repo/2-materials/answers/advanced/os/A01-OS-003/experiment/inside.py"]
    r = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(r.stdout.strip().splitlines()[-1])
    (HERE / "fileio.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(data, ensure_ascii=False))


if __name__ == "__main__":
    main()
