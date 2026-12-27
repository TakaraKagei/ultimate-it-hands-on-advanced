"""A01-CAP-005-H1 のチェックで使う、守りの固い API（模範解答 app/members_api.py の写し）。攻め方が「通らない」ことも確かめるため。"""


import json
import re
import sqlite3
import threading
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

RECEIPT = re.compile(r"[0-9a-f]{32}\.txt")


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 128


class Bad(Exception):
    def __init__(self, status, code, message):
        self.status, self.code, self.message = status, code, message


def open_members(path, users):
    c = sqlite3.connect(str(path), isolation_level=None, check_same_thread=False)
    c.row_factory = sqlite3.Row
    c.executescript("""
        CREATE TABLE IF NOT EXISTS members (user TEXT PRIMARY KEY, nickname TEXT, points INTEGER, role TEXT);
        CREATE TABLE IF NOT EXISTS audit (at TEXT, user TEXT, action TEXT, detail TEXT);
    """)
    for u in users:
        c.execute("INSERT OR IGNORE INTO members VALUES (?, ?, 100, 'member')", (u, u))
    return c


def make_members_server(store, members_path, tokens, receipts_dir, port=0):
    db = open_members(members_path, sorted(set(tokens.values())))
    lock = threading.Lock()
    root = Path(receipts_dir).resolve()

    def audit(user, action, detail):
        db.execute("INSERT INTO audit VALUES (?, ?, ?, ?)",
                   (datetime.now(UTC).isoformat(timespec="milliseconds"), user, action, json.dumps(detail)))

    def member(user):
        r = db.execute("SELECT user, nickname, points FROM members WHERE user = ?", (user,)).fetchone()
        return dict(r)

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, status, body, ctype="application/json"):
            data = (json.dumps(body, ensure_ascii=False) if ctype == "application/json" else body).encode()
            self.send_response(status)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def body(self, keys):
            try:
                n = int(self.headers.get("Content-Length", 0))
                b = json.loads(self.rfile.read(n))
            except (ValueError, UnicodeDecodeError):
                raise Bad(400, "bad_json", "JSON として読めません")
            if not isinstance(b, dict) or set(b) != set(keys):
                raise Bad(400, "bad_body", f"送れる項目は {', '.join(keys)} だけです")
            return b

        def route(self, method):
            a = self.headers.get("Authorization", "")
            user = tokens.get(a[7:]) if a.startswith("Bearer ") else None
            if user is None:
                raise Bad(401, "unauthorized", "ログインしてください")
            u = urlparse(self.path)
            parts = u.path.strip("/").split("/")
            if method == "GET" and parts[0] == "members" and len(parts) == 2:
                if parts[1] not in ("me", user):
                    raise Bad(404, "not_found", "ありません")
                return 200, member(user)
            if method == "PATCH" and u.path == "/members/me":
                nick = self.body(["nickname"])["nickname"]
                if not isinstance(nick, str) or not 1 <= len(nick) <= 20 or not nick.isprintable():
                    raise Bad(400, "bad_nickname", "ニックネームは 1〜20 文字です")
                with lock:
                    db.execute("UPDATE members SET nickname = ? WHERE user = ?", (nick, user))
                    audit(user, "nickname", {"nickname": nick})
                return 200, member(user)
            if method == "POST" and u.path == "/points/redeem":
                n = self.body(["points"])["points"]
                if type(n) is not int or n < 1:
                    raise Bad(400, "bad_points", "使うポイントは 1 以上の整数です")
                with lock:
                    cur = db.execute("UPDATE members SET points = points - ? WHERE user = ? AND points >= ?", (n, user, n))
                    if cur.rowcount == 0:
                        raise Bad(409, "not_enough", "ポイントが足りません")
                    audit(user, "redeem", {"points": n})
                return 200, member(user)
            if method == "GET" and u.path == "/orders/search":
                sku = parse_qs(u.query).get("sku", [""])[0]
                rows = store.conn().execute("SELECT id, sku, qty FROM orders WHERE user = ? AND sku = ?", (user, sku))
                return 200, [dict(r) for r in rows]
            if method == "GET" and u.path == "/receipts":
                name = parse_qs(u.query).get("file", [""])[0]
                if not RECEIPT.fullmatch(name) or store.get_order(user, name[:32]) is None:
                    raise Bad(404, "not_found", "ありません")
                p = (root / name).resolve()
                if p.parent != root or not p.is_file():
                    raise Bad(404, "not_found", "ありません")
                return 200, p.read_text(encoding="utf-8")
            raise Bad(404, "not_found", "ありません")

        def handle_any(self, method):
            try:
                status, body = self.route(method)
                self.send(status, body, "application/json" if not isinstance(body, str) else "text/plain")
            except Bad as e:
                self.send(e.status, {"code": e.code, "message": e.message})
            except Exception:
                self.send(500, {"code": "internal", "message": "サーバーで問題が起きました"})

        def do_GET(self):
            self.handle_any("GET")

        def do_PATCH(self):
            self.handle_any("PATCH")

        def do_POST(self):
            self.handle_any("POST")

    return Server(("127.0.0.1", port), H)
