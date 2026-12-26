"""03章06の図のための実験。Linux の実験室（uitho-lab）のコンテナの中で動かす（2分半ほど。項目ごとに同時）。

    .venv/bin/python 2-materials/answers/advanced/net/A01-NET-006/experiment/exp_dns.py [ttl minttl lower negative public]
"""

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]


def docker(*args):
    cmd = ["docker", "run", "--rm", "-v", f"{ROOT}:/repo:ro", "uitho-lab", "python3",
           "/repo/2-materials/answers/advanced/net/A01-NET-006/experiment/inside.py", *args]
    r = subprocess.run(cmd, capture_output=True, text=True)
    lines = [x for x in r.stdout.strip().splitlines() if x.startswith("{")]
    if not lines:
        print(r.stdout[-1500:], r.stderr[-1500:])
        raise SystemExit(1)
    return json.loads(lines[-1])


def main(*sections):
    sections = sections or ("ttl", "minttl", "lower", "negative", "public")
    path = HERE / "dns.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    jobs = []
    if "ttl" in sections:
        jobs += [("ttl", t) for t in ("5", "30", "60")]
    jobs += [(s,) for s in ("minttl", "lower", "negative", "public") if s in sections]
    with ThreadPoolExecutor(len(jobs)) as ex:
        res = list(ex.map(lambda a: (a, docker(*a)), jobs))
    for a, r in res:
        if a[0] == "ttl":
            data.setdefault("ttl", {})[a[1]] = r
        else:
            data[a[0]] = r
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    for k, v in data.items():
        if k == "ttl":
            for t, r in v.items():
                print("ttl", t, r["stale"])
        elif k == "public":
            for n, s in v.items():
                print("public", n, "\n", s[:900])
        else:
            print(k, {kk: vv for kk, vv in v.items() if kk != "watch"})


if __name__ == "__main__":
    main(*sys.argv[1:])
