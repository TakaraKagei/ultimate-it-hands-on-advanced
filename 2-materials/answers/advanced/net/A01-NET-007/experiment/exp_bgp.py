"""03章07の図のための実験。Linux の実験室（uitho-lab）のコンテナの中で動かす（1分ほど）。

    .venv/bin/python 2-materials/answers/advanced/net/A01-NET-007/experiment/exp_bgp.py [ll sim real]

real は、インターネットの RIPEstat に問い合わせる。
"""

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
V6 = ["--cap-add", "NET_ADMIN", "--sysctl", "net.ipv6.conf.all.disable_ipv6=0",
      "--sysctl", "net.ipv6.conf.default.disable_ipv6=0"]


def docker(extra, *cmd):
    r = subprocess.run(["docker", "run", "--rm", *extra, "-v", f"{ROOT}:/repo:ro", "uitho-lab", *cmd],
                       capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-1500:], r.stderr[-1500:])
        raise SystemExit(1)
    return r.stdout.strip()


def ll():
    out = []
    for mac, mode in (("52:54:00:12:34:56", 0), ("02:42:ac:11:00:02", 0), ("00:1a:2b:3c:4d:5e", 0),
                      ("52:54:00:12:34:56", 3), ("52:54:00:12:34:56", 3)):
        line = docker(V6 + ["--sysctl", f"net.ipv6.conf.default.addr_gen_mode={mode}"],
                      "sh", "/repo/1-workspace/03-net/07-ipv6-bgp/tools/ll.sh", mac)
        out.append({"mac": mac, "mode": mode, "addr": line.split()[-1].split("/")[0]})
    return out


def main(*sections):
    sections = sections or ("ll", "sim", "real")
    path = HERE / "bgp.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if "ll" in sections:
        data["ll"] = ll()
    for s in ("sim", "real"):
        if s in sections:
            data[s] = json.loads(docker([], "python3", "/repo/2-materials/answers/advanced/net/A01-NET-007/experiment/inside.py", s))
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    for x in data.get("ll", []):
        print(x)
    sim = data.get("sim", {})
    for k in ("fail_a", "fail_b"):
        if k in sim:
            print(k, [(h["round"], h["unreachable"]) for h in sim[k]["fail"]["history"]])
    for k in ("hijack48", "hijack49"):
        if k in sim:
            after = sim[k]["hijack"]["after"]
            print(k, "→あやしい AS：", sum(v["to"] == "あやしい AS" for v in after.values()), "/", len(after))
    if "leak" in sim:
        print("leak through shop", sim["leak"]["through_shop"], "normal", sim["normal"]["through_shop"])
    for p, v in data.get("real", {}).items():
        print(p, v["origins"], v["seeing"], v["total"], v["length"])


if __name__ == "__main__":
    main(*sys.argv[1:])
