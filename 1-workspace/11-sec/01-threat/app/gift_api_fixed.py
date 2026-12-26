"""「ギフトを贈る」API の直した版（白石さんが脅威モデルを見て直した。教材用）。

    python gift_api_fixed.py [ポート]

直したところ（脅威の ID は model/dfd.yaml の要素と STRIDE の文字）：
- 決済の結果は、決済会社と共有した鍵の HMAC 署名を確かめる（provider-S・f3-T）
- 支払う額はサーバーが決める。客から来た price は使わない（f1-T）
- ギフトの ID とコードは推測できない長い乱数。コードの失敗は 5 回で止める（recipient-S・api-D）
- 中身を見られるのは贈った本人だけ（api-I・f5-I）
- 失敗の中身は返さない（api-I）。本文は 16 KB まで（api-D）
- 管理者かどうかは、ログインの情報で決める（api-E）
- 作る・支払う・受け取る・管理の一覧を、だれが・いつ、を付けて記録する（recipient-R・api-R）
"""

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TOKENS = {"tok-alice": ("alice", "customer"), "tok-bob": ("bob", "customer"), "tok-mori": ("mori", "admin")}
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "lab-only-not-a-real-secret").encode()
AUDIT = os.environ.get("AUDIT_LOG", "audit.jsonl")
MAX_BODY = 16 * 1024
MAX_FAILS = 5

db = sqlite3.connect(":memory:", check_same_thread=False)
lock = threading.Lock()
fails = {}
db.execute("""CREATE TABLE gifts (id TEXT PRIMARY KEY, sender TEXT, to_email TEXT, amount INTEGER, price INTEGER,
              message TEXT, code TEXT, status TEXT, redeemed_by TEXT)""")
for s, to, amt in [("bob", "hanako@example.com", 3000), ("bob", "taro@example.com", 5000), ("carol", "jiro@example.com", 1000)]:
    db.execute("INSERT INTO gifts VALUES (?,?,?,?,?,?,?,?,NULL)",
               (secrets.token_urlsafe(16), s, to, amt, amt, "いつもありがとう", secrets.token_urlsafe(12), "paid"))


class Reject(Exception):
    def __init__(self, code, msg):
        self.code, self.msg = code, msg


def audit(event, who, **kw):
    with open(AUDIT, "a", encoding="utf-8") as f:
        f.write(json.dumps({"time": time.time(), "event": event, "who": who, **kw}, ensure_ascii=False) + "\n")


def row(gid):
    r = db.execute("SELECT id, sender, to_email, amount, price, message, status, redeemed_by FROM gifts WHERE id = ?",
                   (gid,)).fetchone()
    keys = ["id", "sender", "to_email", "amount", "price", "message", "status", "redeemed_by"]
    return dict(zip(keys, r)) if r else None


class H(BaseHTTPRequestHandler):
    def send(self, code, body):
        data = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def raw(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_BODY:
            raise Reject(413, "大きすぎる")
        return self.rfile.read(n)

    def body(self, raw=None):
        try:
            return json.loads(raw if raw is not None else self.raw() or b"{}")
        except ValueError:
            raise Reject(400, "JSON ではない")

    def user(self):
        return TOKENS.get((self.headers.get("Authorization") or "").removeprefix("Bearer "))

    def handle_one(self, method):
        parts = self.path.strip("/").split("/")
        with lock:
            if method == "POST" and parts == ["gifts"]:
                u = self.user()
                if not u:
                    raise Reject(401, "ログインが必要")
                b = self.body()
                amount = int(b["amount"])
                if not 500 <= amount <= 50000:
                    raise Reject(400, "金額は 500〜50000 円")
                gid, code = secrets.token_urlsafe(16), secrets.token_urlsafe(12)
                db.execute("INSERT INTO gifts VALUES (?,?,?,?,?,?,?,?,NULL)",
                           (gid, u[0], str(b["to_email"])[:200], amount, amount, str(b.get("message", ""))[:500], code, "unpaid"))
                audit("create", u[0], gift=gid, amount=amount)
                return self.send(201, {"id": gid, "pay": {"provider": "pay.example", "price": amount}})
            if method == "POST" and parts == ["payments", "webhook"]:
                raw = self.raw()
                want = hmac.new(WEBHOOK_SECRET, raw, hashlib.sha256).hexdigest()
                if not hmac.compare_digest(want, self.headers.get("X-Signature", "")):
                    audit("webhook_rejected", "unknown")
                    raise Reject(401, "署名が違う")
                b = self.body(raw)
                db.execute("UPDATE gifts SET status = 'paid' WHERE id = ? AND status = 'unpaid' AND ? = 'paid'",
                           (str(b["gift_id"]), b["status"]))
                audit("paid", "pay.example", gift=str(b["gift_id"]))
                return self.send(200, {"ok": True})
            if method == "GET" and len(parts) == 2 and parts[0] == "gifts":
                u, r = self.user(), row(parts[1])
                if not u or not r or r["sender"] != u[0]:
                    raise Reject(404, "ない")
                return self.send(200, r)
            if method == "POST" and len(parts) == 3 and parts[0] == "gifts" and parts[2] == "redeem":
                gid = parts[1]
                if fails.get(gid, 0) >= MAX_FAILS:
                    raise Reject(429, "失敗が多すぎる。お店に問い合わせてください")
                b = self.body()
                r = db.execute("SELECT status, code FROM gifts WHERE id = ?", (gid,)).fetchone()
                if not r or not hmac.compare_digest(r[1], str(b.get("code", ""))):
                    fails[gid] = fails.get(gid, 0) + 1
                    audit("redeem_failed", str(b.get("name")), gift=gid, ip=self.client_address[0])
                    raise Reject(403, "コードが違う")
                if r[0] != "paid":
                    raise Reject(409, "受け取れない状態")
                db.execute("UPDATE gifts SET status = 'redeemed', redeemed_by = ? WHERE id = ?", (str(b.get("name")), gid))
                audit("redeem", str(b.get("name")), gift=gid, ip=self.client_address[0])
                return self.send(200, {"ok": True})
            if method == "GET" and parts == ["admin", "gifts"]:
                u = self.user()
                if not u or u[1] != "admin":
                    raise Reject(403, "管理者だけ")
                audit("admin_list", u[0])
                ids = [r[0] for r in db.execute("SELECT id FROM gifts ORDER BY rowid")]
                return self.send(200, [row(i) for i in ids])
            raise Reject(404, "ない")

    def run(self, method):
        try:
            self.handle_one(method)
        except Reject as e:
            self.send(e.code, {"error": e.msg})
        except Exception:
            eid = secrets.token_hex(4)
            print(eid, traceback.format_exc(), file=sys.stderr, flush=True)
            self.send(500, {"error": "内部の失敗", "error_id": eid})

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
