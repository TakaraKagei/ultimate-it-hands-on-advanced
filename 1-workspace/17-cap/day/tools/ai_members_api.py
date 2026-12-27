"""AI が最初に書いた「会員とポイント」の API（比べるための、わざと危ない例。127.0.0.1 の練習用）。

GET   /members/me              自分の会員情報
GET   /members/{user}          会員情報（← 誰の分でも見える）
PATCH /members/me              ニックネームを変える（← 送られた項目を全部書きこむ）
POST  /points/redeem           ポイントを使う（← マイナスも使える）
GET   /orders/search?sku=...   自分の注文を商品で探す（← SQL を文字列でつないでいる）
GET   /receipts?file=...       レシートを読む（← ファイル名をそのまま使う）
失敗したとき                    ← Python のエラーの全文を返す
"""

import json
import sqlite3
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 128


def open_members(path, users):
    c = sqlite3.connect(str(path), isolation_level=None, check_same_thread=False)
    c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS members (user TEXT PRIMARY KEY, nickname TEXT, points INTEGER, role TEXT)")
    for u in users:
        c.execute("INSERT OR IGNORE INTO members VALUES (?, ?, 100, 'member')", (u, u))
    return c


def make_members_server(store, members_path, tokens, receipts_dir, port=0):
    db = open_members(members_path, sorted(set(tokens.values())))
    lock = threading.Lock()

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, status, body):
            data = (json.dumps(body, ensure_ascii=False) if not isinstance(body, str) else body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json" if not isinstance(body, str) else "text/plain")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def me(self):
            a = self.headers.get("Authorization", "")
            return tokens.get(a[7:]) if a.startswith("Bearer ") else None

        def body(self):
            n = int(self.headers.get("Content-Length", 0))
            return json.loads(self.rfile.read(n) or b"{}")

        def handle_any(self, method):
            try:
                user = self.me()
                if user is None:
                    return self.send(401, {"code": "unauthorized", "message": "ログインしてください"})
                u = urlparse(self.path)
                if method == "GET" and u.path.startswith("/members/"):
                    who = user if u.path == "/members/me" else u.path.split("/")[2]
                    r = db.execute("SELECT user, nickname, points, role FROM members WHERE user = ?", (who,)).fetchone()
                    return self.send(200, dict(r)) if r else self.send(404, {"code": "not_found", "message": "ありません"})
                if method == "PATCH" and u.path == "/members/me":
                    b = self.body()
                    with lock:
                        for k, v in b.items():
                            db.execute(f"UPDATE members SET {k} = ? WHERE user = ?", (v, user))
                    return self.send(200, dict(db.execute("SELECT * FROM members WHERE user = ?", (user,)).fetchone()))
                if method == "POST" and u.path == "/points/redeem":
                    n = self.body()["points"]
                    with lock:
                        db.execute("UPDATE members SET points = points - ? WHERE user = ?", (n, user))
                    return self.send(200, dict(db.execute("SELECT * FROM members WHERE user = ?", (user,)).fetchone()))
                if method == "GET" and u.path == "/orders/search":
                    sku = parse_qs(u.query).get("sku", [""])[0]
                    rows = store.conn().execute(
                        f"SELECT id, sku, qty FROM orders WHERE user = '{user}' AND sku = '{sku}'").fetchall()
                    return self.send(200, [dict(r) for r in rows])
                if method == "GET" and u.path == "/receipts":
                    name = parse_qs(u.query).get("file", [""])[0]
                    return self.send(200, (Path(receipts_dir) / name).read_text(encoding="utf-8"))
                return self.send(404, {"code": "not_found", "message": "ありません"})
            except Exception:
                return self.send(500, traceback.format_exc())

        def do_GET(self):
            self.handle_any("GET")

        def do_PATCH(self):
            self.handle_any("PATCH")

        def do_POST(self):
            self.handle_any("POST")

    return Server(("127.0.0.1", port), H)
