"""注文の API（練習用）。あなたの paging.py と idem.py を使う。

    python3 tools/orders_server.py 9000 [--idem] [--drop 0.2] [--feed 5] [--cancel 2] [--seed 500]

  --idem       POST に Idempotency-Key を求め、idem.handle で1回だけ処理する
  --drop P     注文を作ったあと、確率 P で、返事を送らずに接続を切る（返事が途中で消えたつもり）
  --feed R     1秒に R 件、新しい注文が入る（ほかの店から）
  --cancel R   1秒に R 件、古い注文が取り消される（消える）
  --seed N     最初に N 件の注文を入れておく

  POST /v1/orders                  {"ref": "レシート番号", "store": "...", "items": [{"name", "qty", "price"}]}
  GET  /v1/orders?limit=20&offset=0      offset でページ分け（paging.offset_sql）
  GET  /v1/orders?limit=20&cursor=...    カーソルでページ分け（paging.keyset_sql）
  GET  /debug/ids?upto=<id>        id が upto 以下で、今残っている注文の id のリスト
  GET  /stats                      注文の数・レシート番号の種類の数・重なり
"""

import json
import random
import sqlite3
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import idem  # noqa: E402
import paging  # noqa: E402

DB = sqlite3.connect(":memory:", check_same_thread=False)
DB.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, created REAL, store TEXT, total INTEGER, ref TEXT)")
DB.execute("CREATE INDEX by_time ON orders (created, id)")
LOCK = threading.Lock()
CFG = {"idem": False, "drop": 0.0}
STORE = idem.IdempotencyStore()
RNG = random.Random(7)


def insert(store, total, ref):
    with LOCK:
        cur = DB.execute("INSERT INTO orders (created, store, total, ref) VALUES (?, ?, ?, ?)",
                         (round(time.time(), 3), store, total, ref))
        DB.commit()
        return cur.lastrowid


def create(body):
    d = json.loads(body)
    time.sleep(0.05)   # 在庫の確認や決済のつもり
    total = sum(int(i["qty"]) * int(i["price"]) for i in d["items"])
    oid = insert(d["store"], total, d.get("ref"))
    return 201, {"id": oid, "total": total}


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_POST(self):
        if urlparse(self.path).path != "/v1/orders":
            return self.send(404, idem.problem(404, "Not Found"))
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        try:
            json.loads(body)
        except ValueError:
            return self.send(400, idem.problem(400, "Bad Request", "中身が JSON ではありません"))
        if CFG["idem"]:
            status, d, replay = idem.handle(STORE, self.headers.get("Idempotency-Key"), "POST", "/v1/orders", body,
                                            lambda: create(body))
        else:
            (status, d), replay = create(body), False
        if status == 201 and not replay and RNG.random() < CFG["drop"]:
            self.close_connection = True
            self.connection.close()
            return
        self.send(status, d, {"Idempotent-Replayed": "true"} if replay else None)

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == "/stats":
            with LOCK:
                n, refs = DB.execute("SELECT COUNT(*), COUNT(DISTINCT ref) FROM orders WHERE ref IS NOT NULL").fetchone()
                total = DB.execute("SELECT COUNT(*), MAX(id) FROM orders").fetchone()
            return self.send(200, {"orders": total[0], "max_id": total[1], "with_ref": n, "distinct_refs": refs,
                                   "duplicates": n - refs})
        if u.path == "/debug/ids":
            with LOCK:
                ids = [r[0] for r in DB.execute("SELECT id FROM orders WHERE id <= ?", (int(q.get("upto", 0)),))]
            return self.send(200, {"ids": ids})
        if u.path != "/v1/orders":
            return self.send(404, idem.problem(404, "Not Found"))
        limit = min(int(q.get("limit", 20)), 100)
        try:
            if "cursor" in q or q.get("mode") == "cursor":
                sql, params = paging.keyset_sql(limit, q.get("cursor"))
            else:
                sql, params = paging.offset_sql(limit, int(q.get("offset", 0)))
        except ValueError as e:
            return self.send(400, idem.problem(400, "Bad Request", str(e)))
        with LOCK:
            rows = [dict(zip(("id", "created", "store", "total"), r)) for r in DB.execute(sql, params)]
        nxt = {}
        if "cursor" in q or q.get("mode") == "cursor":
            if len(rows) > limit:
                rows = rows[:limit]
                nxt["cursor"] = paging.encode_cursor({"created": rows[-1]["created"], "id": rows[-1]["id"]})
        elif len(rows) == limit:
            nxt["offset"] = int(q.get("offset", 0)) + limit
        self.send(200, {"orders": rows, "next": nxt or None})

    def send(self, status, d, extra=None):
        body = json.dumps(d, ensure_ascii=False).encode()
        self.send_response(status)
        ctype = "application/problem+json" if status >= 400 else "application/json"
        self.send_header("Content-Type", ctype)
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def background(feed, cancel):
    while True:
        time.sleep(0.05)
        if feed and RNG.random() < feed * 0.05:
            insert("other", 1000, None)
        if cancel and RNG.random() < cancel * 0.05:
            with LOCK:
                r = DB.execute("SELECT id FROM orders ORDER BY RANDOM() LIMIT 1").fetchone()
                if r:
                    DB.execute("DELETE FROM orders WHERE id = ?", r)
                    DB.commit()


def main(port, *opts):
    o = list(opts)
    val = lambda name, d: float(o[o.index(name) + 1]) if name in o else d  # noqa: E731
    CFG["idem"] = "--idem" in o
    CFG["drop"] = val("--drop", 0.0)
    t0 = time.time() - 3600
    with LOCK:
        for i in range(int(val("--seed", 0))):
            DB.execute("INSERT INTO orders (created, store, total, ref) VALUES (?, ?, ?, NULL)",
                       (round(t0 + i * 0.5, 3), f"store{i % 12:03d}", 500 + i % 7 * 100))
        DB.commit()
    threading.Thread(target=background, args=(val("--feed", 0), val("--cancel", 0)), daemon=True).start()
    print(f"注文の API :{port}（冪等キー {'あり' if CFG['idem'] else 'なし'}、切る確率 {CFG['drop']}）", flush=True)
    ThreadingHTTPServer(("127.0.0.1", int(port)), H).serve_forever()


if __name__ == "__main__":
    main(*sys.argv[1:])
