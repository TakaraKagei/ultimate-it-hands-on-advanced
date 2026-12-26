"""02章02の図のための実験。Linux の実験室（uitho-lab）のコンテナの中で動かす（2分ほど）。

    .venv/bin/python 2-materials/answers/advanced/os/A01-OS-002/experiment/exp_memory.py
"""

import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
INSIDE = "/repo/2-materials/answers/advanced/os/A01-OS-002/experiment/inside.py"


def run(extra, arg):
    cmd = ["docker", "run", "--rm", *extra, "-v", f"{ROOT}:/repo:ro", "uitho-lab", "python3", INSIDE, arg]
    r = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(r.stdout.strip().splitlines()[-1])


def main():
    data = {"basic": run([], "basic"), "oom": run(["--memory=256m", "--memory-swap=256m"], "oom")}
    (HERE / "memory.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in data["basic"].items() if k != "curve"}, ensure_ascii=False))
    print(json.dumps(data["oom"], ensure_ascii=False))


if __name__ == "__main__":
    main()
