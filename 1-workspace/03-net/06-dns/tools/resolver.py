"""練習用の、キャッシュする DNS サーバー（フルサービスリゾルバーのまね）。答えを TTL のあいだ覚えておく。

    python3 tools/resolver.py 5301 5300               # :5301 で受け、:5300 の権威サーバーに聞く
    python3 tools/resolver.py 5302 5300 --min-ttl 120  # TTL が120秒より短くても、120秒覚える（行儀の悪いキャッシュ）

返すときは、残りの TTL に書きかえる。NXDOMAIN は、SOA の TTL と MINIMUM の小さいほうだけ覚える。
"""

import socket
import struct
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import dnsmsg as D  # noqa: E402


def main(port, upstream, *opts):
    o = list(opts)
    min_ttl = int(o[o.index("--min-ttl") + 1]) if "--min-ttl" in o else 0
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", int(port)))
    up = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    up.settimeout(2)
    cache = {}                                       # (名前, 種類) -> (覚えた時刻, 覚える秒, 答え, 種類, rcode, 権威部)
    print(f"キャッシュ DNS :{port} → :{upstream}（最短 {min_ttl} 秒）", flush=True)
    while True:
        data, addr = s.recvfrom(4096)
        q = D.parse(data)
        key = (q["questions"][0][0].lower(), q["questions"][0][1])
        now = time.monotonic()
        hit = cache.get(key)
        if hit and now - hit[0] < hit[1]:
            left = int(hit[1] - (now - hit[0]))
            ans = [(r["name"], r["type"], min(r["ttl"], left), r["data"]) for r in hit[2]]
            auth = [(r["name"], r["type"], min(r["ttl"], left), r["data"]) for r in hit[4]]
            resp = D.build_response(data, ans, hit[3], auth, aa=False)
        else:
            up.sendto(data, ("127.0.0.1", int(upstream)))
            try:
                resp = up.recv(4096)
            except OSError:
                continue
            r = D.parse(resp)
            if r["answers"]:
                keep = min(x["ttl"] for x in r["answers"])
            elif r["authority"] and r["authority"][0]["type"] == "SOA":
                soa = r["authority"][0]
                keep = min(soa["ttl"], soa["data"]["minimum"])
            else:
                keep = 0
            keep = max(keep, min_ttl)
            rcode = {"NOERROR": 0, "NXDOMAIN": 3}.get(r["rcode"], 2)
            cache[key] = (now, keep, r["answers"], rcode, r["authority"])
            resp = resp[:2] + struct.pack("!H", struct.unpack("!H", resp[2:4])[0] & ~0x0400 | 0x0080) + resp[4:]
        s.sendto(resp, addr)


if __name__ == "__main__":
    main(*sys.argv[1:])
