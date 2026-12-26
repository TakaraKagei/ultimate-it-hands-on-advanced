"""店のアプリのまね。たくさんの店が、決まった間隔でメニューと画像を取りに来る。

    python3 tools/stores.py 8000 9000 20 30 [--images 10] [--every 2] [--versioned]

  8000：エッジ（または本店に直接）、9000：本店（/meta を読むだけ）、20店、30秒
  --versioned：画像を /img/<名前>.<版>.jpg の名前で取る

結果を1行の JSON で出す：requests・errors・outcomes（X-Cache ごとの数）・p50/p95/max（ミリ秒）・
stale_max（本店で新しい版が出てから、古い版を受け取り続けた最大の秒）・stale_share（古い版を受け取った割合）・
origin（本店の /stats の増え方）
"""

import json
import statistics
import sys
import threading
import time
import urllib.request
from collections import Counter


def get(port, path, headers=None):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", headers=headers or {})
    t0 = time.monotonic()
    with urllib.request.urlopen(req, timeout=15) as r:
        body = r.read()
        return (time.monotonic() - t0) * 1000, r.headers.get("X-Cache", "-"), body


def main(port, origin, n, secs, *opts):
    o = list(opts)
    images = int(o[o.index("--images") + 1]) if "--images" in o else 10
    every = float(o[o.index("--every") + 1]) if "--every" in o else 2.0
    versioned = "--versioned" in o
    meta = json.loads(get(origin, "/meta")[2])
    before = json.loads(get(origin, "/stats")[2])
    lat, outcomes, errors, stale = [], Counter(), [0], []
    lock = threading.Lock()
    end = time.monotonic() + float(secs)

    def store(i):
        time.sleep(i * every / int(n))
        while time.monotonic() < end:
            t_next = time.monotonic() + every
            try:
                ms, xc, body = get(port, "/menu.json")
                now = time.time()
                m = json.loads(body)
                current = int((now - meta["t0"]) // meta["period"])
                behind = (now - (meta["t0"] + (m["version"] + 1) * meta["period"])) if m["version"] < current else 0.0
                rows = [(ms, xc)]
                for k in range(images):
                    p = f"/img/dish{k}.v3.jpg" if versioned else f"/img/dish{k}.jpg"
                    ms2, xc2, _ = get(port, p)
                    rows.append((ms2, xc2))
                with lock:
                    stale.append(behind)
                    for ms_, xc_ in rows:
                        lat.append(ms_)
                        outcomes[xc_] += 1
            except OSError:
                with lock:
                    errors[0] += 1
            time.sleep(max(0, t_next - time.monotonic()))

    ts = [threading.Thread(target=store, args=(i,)) for i in range(int(n))]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    after = json.loads(get(origin, "/stats")[2])
    lat.sort()
    q = statistics.quantiles(lat, n=100) if len(lat) > 1 else [0] * 99
    print(json.dumps({
        "requests": len(lat), "errors": errors[0], "outcomes": dict(outcomes),
        "p50": round(q[49], 1), "p95": round(q[94], 1), "max": round(lat[-1], 1) if lat else 0,
        "stale_max": round(max(stale), 1) if stale else 0,
        "stale_share": round(sum(1 for s in stale if s > 0) / len(stale), 3) if stale else 0,
        "origin": {k: after[k] - before.get(k, 0) for k in after}}))


if __name__ == "__main__":
    main(*sys.argv[1:])
