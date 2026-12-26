"""12-07 のログを作る（作り物）。お店の API の 1 台の、1 時間分のログ。

    python 12-ops/07-logcost/tools/make_logs.py             # fixtures/app_1h.jsonl.gz を作り直す
    python 12-ops/07-logcost/tools/make_logs.py --plain     # 読める形で out/app_1h.jsonl にも書く

中身：
  /healthz      ロードバランサー 3 台が 1 秒ごとに確かめる（INFO が 1 行）
  GET /items    1 秒に 2 件。開始・DB の問い合わせ 2 行（DEBUG）・終了
  POST /orders  1 秒に 0.5 件。開始（注文の中身つき）・DEBUG 4 行・終了。2% は失敗（WARN の再試行と ERROR のスタック）
  遅い要求      全体の 1% は 1.2〜3 秒かかるが、200 で返る（INFO だけ）
  cache_warmer  裏の仕事。0.2 秒ごとに「キャッシュになかった」を DEBUG で書く
"""

import gzip
import json
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

L = Path(__file__).resolve().parent.parent
T0 = datetime(2026, 12, 27, 10, 0, 0, tzinfo=timezone.utc)
NAMES = ["sato", "suzuki", "tanaka", "kato", "ito", "yamamoto", "nakamura", "kobayashi"]
STACK = "\n".join(
    [f'  File "/app/shop/{m}.py", line {n}, in {f}' for m, n, f in
     [("orders", 88, "create"), ("payment", 214, "charge"), ("client", 57, "post"), ("http", 391, "send"),
      ("retry", 44, "call"), ("pool", 120, "get"), ("socket", 733, "connect")] * 4]
    + ["TimeoutError: payment gateway did not answer in 2.0 s"])


def make(seed=12):
    rng = random.Random(seed)
    lines = []

    def at(sec):
        return (T0 + timedelta(seconds=sec)).isoformat(timespec="milliseconds").replace("+00:00", "Z")

    def put(sec, level, route, req, msg, **kw):
        rec = {"ts": at(sec), "level": level, "svc": "shop", "route": route, "req": req, "msg": msg}
        rec.update(kw)
        lines.append((sec, rec))

    n = 0

    def rid():
        nonlocal n
        n += 1
        return f"r{n:06d}"

    for s in range(3600):
        for lb in range(3):
            put(s + lb * 0.31 + rng.random() * 0.01, "INFO", "/healthz", rid(), "ok", status=200, ms=1, lb=f"lb-{lb}")
    for i in range(int(3600 / 0.2)):
        put(i * 0.2, "DEBUG", None, None, "cache miss", job="cache_warmer", key=f"item:{rng.randrange(100000)}")

    def request(route, start, kind):
        req = rid()
        slow = rng.random() < 0.01
        fail = kind == "orders" and rng.random() < 0.02
        ms = rng.uniform(1200, 3000) if slow else rng.lognormvariate(3.4, 0.4)
        user = rng.choice(NAMES)
        if kind == "items":
            put(start, "INFO", route, req, "request start", user=user)
            for q in range(2):
                put(start + ms / 3000 * (q + 1), "DEBUG", route, req, "db query",
                    sql="SELECT id, name, price, stock FROM items WHERE category = %s AND stock > 0 ORDER BY popularity DESC LIMIT 50",
                    rows=rng.randrange(1, 50))
        else:
            body = {"items": [{"id": rng.randrange(1000), "qty": rng.randrange(1, 4)} for _ in range(rng.randrange(1, 4))],
                    "email": f"{user}{rng.randrange(100)}@example.com", "address": "Tokyo, Chiyoda 1-1-1"}
            put(start, "INFO", route, req, "request start", user=user, body=body)
            for q, what in enumerate(["validate", "reserve stock", "price", "charge"]):
                put(start + ms / 5000 * (q + 1), "DEBUG", route, req, what, step=q + 1)
            if fail:
                ms = 2000 + rng.uniform(5, 40)
                put(start + 1.0, "WARN", route, req, "payment retry", attempt=1)
                put(start + ms / 1000, "ERROR", route, req, "payment failed", stack=STACK)
        put(start + ms / 1000, "INFO", route, req, "request end", status=500 if fail else 200, ms=round(ms, 1))

    t = 0.0
    while t < 3600:
        t += rng.expovariate(2.0)
        request("/items", t, "items")
    t = 0.0
    while t < 3600:
        t += rng.expovariate(0.5)
        request("/orders", t, "orders")
    lines.sort(key=lambda x: x[0])
    return [json.dumps(r, ensure_ascii=False, separators=(",", ":")) for s, r in lines if s < 3600]


if __name__ == "__main__":
    text = "\n".join(make()) + "\n"
    with gzip.GzipFile(L / "fixtures" / "app_1h.jsonl.gz", "wb", mtime=0) as f:
        f.write(text.encode())
    print(f"{text.count(chr(10))} 行、{len(text.encode()) / 1e6:.1f} MB（圧縮前）")
    if "--plain" in sys.argv:
        (L / "out").mkdir(exist_ok=True)
        (L / "out" / "app_1h.jsonl").write_text(text, encoding="utf-8")
