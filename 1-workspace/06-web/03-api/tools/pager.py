"""注文の一覧を、最初のページから最後まで読む。読んでいるあいだにも、注文は入ったり消えたりする。

    python3 tools/pager.py 9000 offset|cursor [--limit 20] [--wait 0.05]

結果を1行の JSON で出す：pages・seen（読んだ件数）・duplicates（2回読んだ注文）・
missing（読み始めたときにあり、読み終わったときにも残っているのに、一度も読まなかった注文）
"""

import json
import sys
import time
import urllib.request
from collections import Counter


def get(port, path):
    with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}") as r:
        return json.loads(r.read())


def main(port, mode, *opts):
    o = list(opts)
    limit = int(o[o.index("--limit") + 1]) if "--limit" in o else 20
    wait = float(o[o.index("--wait") + 1]) if "--wait" in o else 0.05
    start_max = get(port, "/stats")["max_id"]
    seen = Counter()
    pages = 0
    q = f"limit={limit}" + ("&mode=cursor" if mode == "cursor" else "&offset=0")
    while True:
        d = get(port, f"/v1/orders?{q}")
        pages += 1
        for r in d["orders"]:
            seen[r["id"]] += 1
        if not d["next"]:
            break
        nxt = d["next"]
        q = f"limit={limit}&" + (f"cursor={nxt['cursor']}" if "cursor" in nxt else f"offset={nxt['offset']}")
        time.sleep(wait)
    still = set(get(port, f"/debug/ids?upto={start_max}")["ids"])
    print(json.dumps({"mode": mode, "pages": pages, "seen": sum(seen.values()),
                      "duplicates": sum(1 for v in seen.values() if v > 1),
                      "missing": len(still - set(seen))}))


if __name__ == "__main__":
    main(*sys.argv[1:])
