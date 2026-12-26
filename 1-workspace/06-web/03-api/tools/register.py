"""レジのまね。注文を送り、返事が来なければやり直す。

    python3 tools/register.py 9000 100 [--key] [--threads 4] [--retries 3]

  --key：注文ごとに冪等キー（UUID）を作り、やり直しでも同じキーを送る

結果を1行の JSON で出す：sent（送りたかった注文）・retries（やり直した回数）・failed（あきらめた）・
server（本店の /stats の増え方）
"""

import json
import sys
import threading
import urllib.error
import urllib.request
import uuid


def post(port, body, key):
    hd = {"Content-Type": "application/json"}
    if key:
        hd["Idempotency-Key"] = key
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/orders", data=body, headers=hd, method="POST")
    with urllib.request.urlopen(req, timeout=5) as r:
        return r.status


def stats(port):
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/stats") as r:
        return json.loads(r.read())


def main(port, n, *opts):
    o = list(opts)
    use_key = "--key" in o
    threads = int(o[o.index("--threads") + 1]) if "--threads" in o else 4
    max_retry = int(o[o.index("--retries") + 1]) if "--retries" in o else 3
    before = stats(port)
    counts = {"retries": 0, "failed": 0, "codes": {}}
    lock = threading.Lock()
    todo = list(range(int(n)))

    def worker():
        while True:
            with lock:
                if not todo:
                    return
                i = todo.pop()
            body = json.dumps({"ref": f"R{i:05d}", "store": "store007",
                               "items": [{"name": "coffee", "qty": 2, "price": 450}]}).encode()
            key = str(uuid.uuid4()) if use_key else None
            for attempt in range(max_retry + 1):
                try:
                    code = post(port, body, key)
                except urllib.error.HTTPError as e:
                    code = e.code
                except OSError:
                    with lock:
                        counts["retries"] += 1 if attempt < max_retry else 0
                        if attempt == max_retry:
                            counts["failed"] += 1
                    continue
                with lock:
                    counts["codes"][str(code)] = counts["codes"].get(str(code), 0) + 1
                break

    ts = [threading.Thread(target=worker) for _ in range(threads)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    after = stats(port)
    print(json.dumps({"sent": int(n), **counts,
                      "server": {k: after[k] - before[k] for k in ("with_ref", "distinct_refs", "duplicates")}}))


if __name__ == "__main__":
    main(*sys.argv[1:])
