"""06章05の図のための実験。Linux の実験室（uitho-lab）のコンテナの中で動かす（3分ほど）。

    .venv/bin/python 2-materials/answers/advanced/web/A01-WEB-005/experiment/exp_passkey.py
"""

import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]


def main():
    r = subprocess.run(["docker", "run", "--rm", "-v", f"{ROOT}:/repo:ro", "uitho-lab", "python3",
                        "/repo/2-materials/answers/advanced/web/A01-WEB-005/experiment/inside.py"],
                       capture_output=True, text=True)
    lines = [x for x in r.stdout.splitlines() if x.startswith("{")]
    if not lines:
        print(r.stdout[-2000:], r.stderr[-2000:])
        raise SystemExit(1)
    data = json.loads(lines[-1])
    (HERE / "passkey.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(data, ensure_ascii=False, indent=1)[:6000])


if __name__ == "__main__":
    main()
