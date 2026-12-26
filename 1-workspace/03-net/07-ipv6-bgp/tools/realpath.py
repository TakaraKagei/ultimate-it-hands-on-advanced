"""本物のインターネットで、接頭辞がどう見えているかを RIPEstat（RIPE NCC の公開データ）で調べる。

    python3 tools/realpath.py 1.1.1.0/24

世界中の経路収集装置（RIS）から見た、出している AS、見えている割合、AS の道の長さを出す。
"""

import json
import sys
import urllib.parse
import urllib.request
from collections import Counter


def get(name, resource):
    url = f"https://stat.ripe.net/data/{name}/data.json?" + urllib.parse.urlencode({"resource": resource})
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)["data"]


def main(prefix, *opts):
    st = get("routing-status", prefix)
    lg = get("looking-glass", prefix)
    paths = [p["as_path"].split() for r in lg["rrcs"] for p in r["peers"]]
    v = "v6" if ":" in prefix else "v4"
    vis = st["visibility"][v]
    out = {
        "prefix": prefix,
        "origins": [o["origin"] for o in st["origins"]],
        "seeing": vis["ris_peers_seeing"], "total": vis["total_ris_peers"],
        "paths": len(paths),
        "length": dict(sorted(Counter(len(p) for p in paths).items())),
        "examples": [" ".join(p) for p in paths[:5]],
    }
    if "--json" in opts:
        print(json.dumps(out))
        return
    print(f"{prefix}：出している AS {out['origins']}、見えている {out['seeing']}/{out['total']}")
    print(f"集めた道 {out['paths']} 本。長さ（AS の数）ごとの本数：{out['length']}")
    for e in out["examples"]:
        print("  例：", e)


if __name__ == "__main__":
    main(*sys.argv[1:])
