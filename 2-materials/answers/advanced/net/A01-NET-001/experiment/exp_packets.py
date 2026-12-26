"""03章01の図のための実験。Linux の実験室（uitho-lab）のコンテナの中で動かす（2分ほど）。

    .venv/bin/python 2-materials/answers/advanced/net/A01-NET-001/experiment/exp_packets.py
"""

import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]


def main():
    cmd = ["docker", "run", "--rm", "--cap-add", "NET_ADMIN", "-v", f"{ROOT}:/repo:ro", "uitho-lab", "python3",
           "/repo/2-materials/answers/advanced/net/A01-NET-001/experiment/inside.py"]
    r = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(r.stdout.strip().splitlines()[-1])
    (HERE / "packets.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    for run in data["runs"]:
        print({k: (round(v, 1) if isinstance(v, float) else v) for k, v in run.items() if k not in ("points", "timeline")})


if __name__ == "__main__":
    main()
