"""名前を何秒かおきに引き、答えが変わった時刻を記録する（お客さまのアプリのまね）。

    python3 tools/watch.py 5301 menu.shop.test 90 [間隔の秒（0.5）]

結果を1行の JSON で出す：[[始めてからの秒, 答え], ...]（変わったときだけ）。答えがなければ "NXDOMAIN"。
"""

import json
import socket
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import dnsmsg as D  # noqa: E402


def ask(port, name):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(2)
    s.sendto(D.build_query(name, "A"), ("127.0.0.1", int(port)))
    r = D.parse(s.recv(4096))
    s.close()
    a = [x["data"] for x in r["answers"] if x["type"] == "A"]
    return a[0] if a else r["rcode"]


def main(port, name, secs, every="0.5"):
    t0, last, out = time.monotonic(), None, []
    while time.monotonic() - t0 < float(secs):
        try:
            a = ask(port, name)
        except OSError:
            a = "timeout"
        if a != last:
            out.append([round(time.monotonic() - t0, 2), a])
            last = a
        time.sleep(float(every))
    print(json.dumps(out))


if __name__ == "__main__":
    main(*sys.argv[1:])
