"""こもれびの「ギフトを贈る」API の試作（教材用。わざと穴を残してある。本番で使わない）。

    python gift_api.py [ポート]      ポート 0 なら空いている番号。127.0.0.1 だけで待ち受ける

    POST /gifts                 贈る（要ログイン）。{"to_email", "amount", "price", "message"}
    POST /payments/webhook      決済会社からの結果。{"gift_id", "status"}
    GET  /gifts/<id>            ギフトの中身
    POST /gifts/<id>/redeem     受け取る。{"code", "name"}
    GET  /admin/gifts           管理者の一覧
"""

import json
import random
import sqlite3
import sys
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TOKENS = {"tok-alice": ("alice", "customer"), "tok-bob": ("bob", "customer"), "tok-mori": ("mori", "admin")}

db = sqlite3.connect(":memory:", check_same_thread=False)
lock = threading.Lock()
db.execute("""CREATE TABLE gifts (id INTEGER PRIMARY KEY AUTOINCREMENT, sender TEXT, to_email TEXT, amount INTEGER,
              price INTEGER, message TEXT, code TEXT, status TEXT, redeemed_by TEXT)""")
for s, to, amt in [("bob", "hanako@example.com", 3000), ("bob", "taro@example.com", 5000), ("carol", "jiro@example.com", 1000)]:
    db.execute("INSERT INTO gifts (sender, to_email, amount, price, message, code, status) VALUES (?,?,?,?,?,?,?)",
               (s, to, amt, amt, "いつもありがとう", f"{random.randint(0, 9999):04d}", "paid"))


def row(gid):
    r = db.execute("SELECT id, sender, to_email, amount, price, message, status, redeemed_by FROM gifts WHERE id = ?",
                   (gid,)).fetchone()
    keys = ["id", "sender", "to_email", "amount", "price", "message", "status", "redeemed_by"]
    return dict(zip(keys, r)) if r else None


class H(BaseHTTPRequestHandler):
    def send(self, code, body):
        data = (body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json" if not isinstance(body, str) else "text/plain")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def user(self):
        return TOKENS.get((self.headers.get("Authorization") or "").removeprefix("Bearer "))

    def handle_one(self, method):
        parts = self.path.strip("/").split("/")
        with lock:
            if method == "POST" and parts == ["gifts"]:
                u = self.user()
                if not u:
                    return self.send(401, {"error": "ログインが必要"})
                b = self.body()
                code = f"{random.randint(0, 9999):04d}"
                cur = db.execute("INSERT INTO gifts (sender, to_email, amount, price, message, code, status) "
                                 "VALUES (?,?,?,?,?,?,?)",
                                 (u[0], b["to_email"], int(b["amount"]), int(b["price"]), b.get("message", ""), code, "unpaid"))
                return self.send(201, {"id": cur.lastrowid, "pay": {"provider": "pay.example", "price": int(b["price"])}})
            if method == "POST" and parts == ["payments", "webhook"]:
                b = self.body()
                db.execute("UPDATE gifts SET status = ? WHERE id = ?", (b["status"], int(b["gift_id"])))
                return self.send(200, {"ok": True})
            if method == "GET" and len(parts) == 2 and parts[0] == "gifts":
                r = row(int(parts[1]))
                return self.send(200, r) if r else self.send(404, {"error": "ない"})
            if method == "POST" and len(parts) == 3 and parts[0] == "gifts" and parts[2] == "redeem":
                b = self.body()
                r = db.execute("SELECT status FROM gifts WHERE id = ? AND code = ?", (int(parts[1]), b["code"])).fetchone()
                if not r:
                    return self.send(403, {"error": "コードが違う"})
                if r[0] != "paid":
                    return self.send(409, {"error": f"受け取れない状態：{r[0]}"})
                db.execute("UPDATE gifts SET status = 'redeemed', redeemed_by = ? WHERE id = ?", (b.get("name"), int(parts[1])))
                return self.send(200, {"ok": True})
            if method == "GET" and parts == ["admin", "gifts"]:
                if self.headers.get("X-Role") != "admin":
                    return self.send(403, {"error": "管理者だけ"})
                ids = [r[0] for r in db.execute("SELECT id FROM gifts ORDER BY id")]
                return self.send(200, [row(i) for i in ids])
            return self.send(404, {"error": "ない"})

    def run(self, method):
        try:
            self.handle_one(method)
        except Exception:
            self.send(500, traceback.format_exc())

    def do_GET(self):
        self.run("GET")

    def do_POST(self):
        self.run("POST")

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 0), H)
    print("PORT", srv.server_address[1], flush=True)
    srv.serve_forever()
