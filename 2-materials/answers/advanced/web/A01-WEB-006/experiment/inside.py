"""コンテナの中で、知らせの受け取り方を比べる（exp_realtime.py が呼ぶ）。"""

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

SRC = Path("/repo/1-workspace/06-web/06-realtime")
ANS = Path("/repo/2-materials/answers/advanced/web/A01-WEB-006")
W = Path("/tmp/rt")


def bg(*args):
    p = subprocess.Popen([sys.executable, *args], cwd=W, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.8)
    return p


def stores(port, mode, n, secs, *opts):
    out = subprocess.run([sys.executable, "tools/stores.py", str(port), mode, str(n), str(secs), *opts],
                         cwd=W, capture_output=True, text=True)
    if out.returncode:
        raise SystemExit(out.stderr[-3000:])
    r = json.loads(out.stdout.strip().splitlines()[-1])
    print(mode, opts, r, flush=True)
    return r


def main():
    shutil.copytree(SRC, W)
    for f in ("wsframe.py", "sse.py"):
        shutil.copy(ANS / f, W / f)
    res = {}
    hub = bg("tools/order_hub.py", "9000", "--rate", "2")
    res["compare"] = [stores(9000, m, 50, 20, "--interval", "2") for m in ("poll", "longpoll", "sse", "ws")]
    cut = bg("tools/proxy.py", "8001", "9000", "--cut", "4")
    res["cut"] = [stores(8001, m, 50, 20, flag) for m in ("sse", "ws") for flag in ("--resume", "--no-resume")]
    buf = bg("tools/proxy.py", "8002", "9000", "--buffer", "2048")
    res["buffer"] = [stores(8002, "sse", 10, 30), stores(8002, "ws", 10, 30)]
    for p in (cut, buf, hub):
        p.terminate()
    out = json.dumps(res, ensure_ascii=False, indent=1)
    print("JSON:" + json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
