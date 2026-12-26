"""03章05の図のための実験。Linux の実験室（uitho-lab）のコンテナの中で動かす（3分ほど）。

    .venv/bin/python 2-materials/answers/advanced/net/A01-NET-005/experiment/exp_lb.py [strategy fail l4l7 retry]

項目ごとに別のコンテナで、2つずつ同時に動かす（コンテナは CPU 2つ）。結果は lb.json にまとめる。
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
           "/repo/2-materials/answers/advanced/net/A01-NET-005/experiment/inside.py", *args]
    r = subprocess.run(cmd, capture_output=True, text=True)
    lines = [x for x in r.stdout.strip().splitlines() if x.startswith("{")]
    if not lines:
        print(r.stdout[-1500:], r.stderr[-1500:])
        raise SystemExit(1)
    return json.loads(lines[-1])


def main(*sections):
    sections = sections or ("strategy", "fail", "l4l7", "retry")
    path = HERE / "lb.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    jobs = []
    if "strategy" in sections:
        jobs += [("strategy", s) for s in ("rr-nopause", "rr", "random", "least", "p2c")]
    if "fail" in sections:
        jobs += [("fail", m) for m in ("nohealth", "health")]
    if "l4l7" in sections:
        jobs.append(("l4l7",))
    if "retry" in sections:
        jobs += [("retry", w) for w in ("yamada", "ours")]
    with ThreadPoolExecutor(2) as ex:
        res = list(ex.map(lambda a: (a, docker(*a)), jobs))
    for a, r in res:
        if a[0] == "l4l7":
            data["l4l7"] = r
        else:
            data.setdefault(a[0], {})[a[1]] = r
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    for k, v in data.items():
        if k == "l4l7":
            print(k, {m: (x["by_backend"], x["p50"]) for m, x in v.items()})
            continue
        for name, r in v.items():
            res_ = r["result"]
            extra = {kk: r[kk] for kk in ("orders", "lost_replies", "lb_log") if kk in r}
            print(k, name, {kk: res_[kk] for kk in ("sent", "ok", "errors", "p50", "p95", "p99", "max", "by_backend", "errors_per_sec")}, extra)


if __name__ == "__main__":
    main(*sys.argv[1:])
