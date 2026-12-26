"""03章02の図のための実験。Linux の実験室（uitho-lab）のコンテナの中で動かす（5分ほど）。

    .venv/bin/python 2-materials/answers/advanced/net/A01-NET-002/experiment/exp_tcp.py
"""

import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]


SECTIONS = ["sizes", "rcvbuf", "loss", "traces", "images"]


def main(only=None):
    sections = only or SECTIONS
    # 部分ごとに別のコンテナで同時に動かす（コンテナごとにネットワークが分かれているので、たがいに影響しない）
    procs = {s: subprocess.Popen(["docker", "run", "--rm", "--cap-add", "NET_ADMIN", "-v", f"{ROOT}:/repo:ro", "uitho-lab",
                                  "python3", "/repo/2-materials/answers/advanced/net/A01-NET-002/experiment/inside.py", s],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for s in sections}
    old = HERE / "tcp.json"
    data = json.loads(old.read_text(encoding="utf-8")) if only and old.exists() else {}
    for s, p in procs.items():
        o, e = p.communicate()
        if p.returncode:
            print(s, e[-3000:])
            raise SystemExit(1)
        data.update(json.loads(o.strip().splitlines()[-1]))
    (HERE / "tcp.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    for k, v in data.items():
        if k != "traces":
            print(k, v)
    for k, v in data["traces"].items():
        print(k, v["sec"], v["retrans"], max(v["cwnd"]), len(v["t"]))


if __name__ == "__main__":
    import sys
    main(sys.argv[1:] or None)     # 例：exp_tcp.py traces images（その部分だけ測り直す）
