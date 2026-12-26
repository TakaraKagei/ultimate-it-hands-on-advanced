"""コンテナの中で動かす実験（exp_bgp.py から呼ぶ）。結果を JSON で標準出力に出す。

    python3 inside.py sim      # 練習用のインターネットで、ふつう・線が切れる・乗っ取り・経路の漏れ
    python3 inside.py real     # RIPEstat で、本物の接頭辞の見え方
"""

import json
import shutil
import subprocess
import sys

WS = "/tmp/ws"
SOL = "/repo/2-materials/answers/advanced/net/A01-NET-007"


def setup():
    shutil.rmtree(WS, ignore_errors=True)
    shutil.copytree("/repo/1-workspace/03-net/07-ipv6-bgp", WS)
    for f in ("bgpsim.py", "v6plan.py"):
        shutil.copy(f"{SOL}/{f}", WS)


def run(*args):
    r = subprocess.run(["python3", *args, "--json"], cwd=WS, capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def sim():
    setup()
    out = {
        "normal": run("tools/simrun.py", "topology.json"),
        "fail_a": run("tools/simrun.py", "topology.json", "--fail", "64499,64510"),
        "fail_b": run("tools/simrun.py", "topology.json", "--fail", "64500,64510"),
        "hijack48": run("tools/simrun.py", "topology.json", "--hijack", "64511", "2001:db8:4b00::/48"),
        "hijack49": run("tools/simrun.py", "topology.json", "--hijack", "64511",
                        "2001:db8:4b00::/49,2001:db8:4b00:8000::/49"),
        "leak": run("tools/simrun.py", "topology.json", "--policy", "review/shop_router.json"),
    }
    print(json.dumps(out, ensure_ascii=False))


def real():
    setup()
    print(json.dumps({p: run("tools/realpath.py", p) for p in ("1.1.1.0/24", "2606:4700:4700::/48")}))


if __name__ == "__main__":
    {"sim": sim, "real": real}[sys.argv[1]]()
