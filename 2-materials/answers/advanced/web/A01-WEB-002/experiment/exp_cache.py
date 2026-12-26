"""06章02の図のための実験。Linux の実験室（uitho-lab）のコンテナの中で動かす（4分ほど）。

    .venv/bin/python 2-materials/answers/advanced/web/A01-WEB-002/experiment/exp_cache.py
"""

import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]


def main():
    r = subprocess.run(["docker", "run", "--rm", "-v", f"{ROOT}:/repo:ro", "uitho-lab", "python3",
                        "/repo/2-materials/answers/advanced/web/A01-WEB-002/experiment/inside.py"],
                       capture_output=True, text=True)
    lines = [x for x in r.stdout.splitlines() if x.startswith("{")]
    if not lines:
        print(r.stdout[-2000:], r.stderr[-2000:])
        raise SystemExit(1)
    data = json.loads(lines[-1])
    (HERE / "cache.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    for k, v in data.items():
        if k == "peek":
            print(v)
        elif k == "leak":
            print(k, v)
        else:
            print(k, {x: v[x] for x in ("requests", "outcomes", "p50", "p95", "stale_max", "stale_share", "origin")})


if __name__ == "__main__":
    main()
