"""03章04の図のための実験。Linux の実験室（uitho-lab）のコンテナの中で動かす（5分ほど）。

    .venv/bin/python 2-materials/answers/advanced/net/A01-NET-004/experiment/exp_http2.py

損失ごとに別のコンテナで同時に動かす。public は、インターネットにつながっているときだけ意味がある。
"""

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
sys.path.insert(0, str(HERE.parent))


def docker(*args):
    cmd = ["docker", "run", "--rm", "--cap-add", "NET_ADMIN", "-v", f"{ROOT}:/repo:ro", "uitho-lab", "python3",
           "/repo/2-materials/answers/advanced/net/A01-NET-004/experiment/inside.py", *args]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-2000:])
        raise SystemExit(1)
    return json.loads(r.stdout.strip().splitlines()[-1])


def sim():
    import random

    import holsim as H
    random.seed(2026)
    out = {}
    for p in (0.5, 1, 2, 4):
        rows = {"rr": [0, 0], "fifo": [0, 0]}
        for _ in range(200):
            lost = [k for k in range(1200) if random.random() < p / 100]
            for order in rows:
                r = H.compare(60, 20, lost, order=order)
                rows[order][0] += r["tcp_held"] / 200
                rows[order][1] += r["quic_held"] / 200
        out[str(p)] = rows
    return out


def main(*sections):
    """sections を省くと全部。loss・seq・public・sim から選ぶと、それだけを測り直して http2.json にまとめる。"""
    sections = sections or ("loss", "seq", "public", "sim")
    path = HERE / "http2.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    jobs = []
    if "loss" in sections:
        jobs += [("loss", p) for p in ("0", "1", "2", "4")]
    if "seq" in sections:
        jobs.append(("seq",))
    if "public" in sections:
        jobs.append(("public",))
    with ThreadPoolExecutor(3) as ex:
        res = list(ex.map(lambda a: (a, docker(*a)), jobs))
    if "loss" in sections:
        data["loss"] = [r for a, r in res if a[0] == "loss"]
    for a, r in res:
        if a[0] == "seq":
            data["seq"] = r
        if a[0] == "public":
            data["public"] = r["public"]
    if "sim" in sections:
        data["sim"] = sim()
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    import statistics as st
    for r in data.get("loss", []):
        print("loss", r["loss"], {k: (round(st.median(t["total"] for t in v), 2), round(st.median(t["first"] for t in v), 2),
                                      round(max(t["total"] for t in v), 2)) for k, v in r["results"].items()})
    print("seq", data.get("seq"))
    print("public", data.get("public"))
    print("sim", data.get("sim"))

if __name__ == "__main__":
    main(*sys.argv[1:])
