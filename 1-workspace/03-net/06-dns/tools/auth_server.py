"""練習用の、権威 DNS サーバー（UDP）。zone.json の中身を答える。学習者の dnsmsg.py を使う。

    python3 tools/auth_server.py 5300 zone.json

zone.json を書きかえると、次の問い合わせから新しい中身で答える（ファイルの更新時刻を見る）。
名前がなければ NXDOMAIN と、SOA（否定の答えをキャッシュしてよい時間の元）を返す。
"""

import json
import os
import socket
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import dnsmsg as D  # noqa: E402


def load(path, cache={}):
    m = os.path.getmtime(path)
    if cache.get("mtime") != m:
        cache.update(mtime=m, zone=json.loads(Path(path).read_text(encoding="utf-8")))
    return cache["zone"]


def answer(query, zone):
    q = D.parse(query)
    name, qtype = q["questions"][0]
    name = name.lower()
    recs = [r for r in zone["records"] if r["name"] == name]
    soa = zone["soa"]
    soa_rr = (soa["name"], "SOA", soa["ttl"], soa)
    if not recs:
        return D.build_response(query, [], 3, [soa_rr]), "NXDOMAIN"
    out = [(r["name"], r["type"], r["ttl"], r["data"]) for r in recs if r["type"] == qtype]
    if not out:
        cname = [r for r in recs if r["type"] == "CNAME"]
        if cname:
            c = cname[0]
            out = [(c["name"], "CNAME", c["ttl"], c["data"])]
            out += [(r["name"], r["type"], r["ttl"], r["data"]) for r in zone["records"]
                    if r["name"] == c["data"] and r["type"] == qtype]
    return D.build_response(query, out, 0, [] if out else [soa_rr]), f"{len(out)}件"


def main(port="5300", zone="zone.json"):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", int(port)))
    print(f"権威 DNS :{port}（{zone}）", flush=True)
    while True:
        data, addr = s.recvfrom(4096)
        try:
            resp, note = answer(data, load(zone))
        except (ValueError, IndexError, KeyError) as e:
            print("読めない問い合わせ", e, flush=True)
            continue
        s.sendto(resp, addr)


if __name__ == "__main__":
    main(*sys.argv[1:])
