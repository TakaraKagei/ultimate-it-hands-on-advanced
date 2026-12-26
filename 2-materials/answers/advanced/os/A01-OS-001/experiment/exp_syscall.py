"""02章01の図のための実験。Linux の実験室（uitho-lab）のコンテナの中で動かす（2分ほど）。

    docker build -t uitho-lab 1-workspace/lab      # まだなら
    .venv/bin/python 2-materials/answers/advanced/os/A01-OS-001/experiment/exp_syscall.py
"""

import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]


def main():
    cmd = ["docker", "run", "--rm", "-v", f"{ROOT}:/repo:ro", "uitho-lab", "sh", "-c",
           "cp -r /repo/1-workspace/02-os/01-syscall /tmp/w && "
           "cp /repo/2-materials/answers/advanced/os/A01-OS-001/aggregate_fixed.py /tmp/w/ && "
           "python3 /repo/2-materials/answers/advanced/os/A01-OS-001/experiment/inside.py"]
    r = subprocess.run(cmd, capture_output=True, text=True, check=True)
    print(r.stderr)
    data = json.loads(r.stdout.strip().splitlines()[-1])
    (HERE / "syscall.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print({k: v for k, v in data.items() if k not in ("variants",)})


if __name__ == "__main__":
    main()
