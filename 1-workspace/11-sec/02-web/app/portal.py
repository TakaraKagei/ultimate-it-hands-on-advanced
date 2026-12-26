"""こもれびの店舗ポータルの試作（教材用。わざと穴を残してある。本番で使わない）。

    python portal.py [ポート]       127.0.0.1 だけで待ち受ける（既定 8601）

    GET  /login?user=alice        練習用のログイン（パスワードなし）。session の Cookie を渡す
    GET  /search?q=...            メニューを探す
    GET  /preview?url=...         メニューの写真の URL を、サーバーが取りに行って見せる
    GET  /settings/email?to=...   通知のメールアドレスを変える（山田さんが「簡単だから」と GET にした）
    POST /settings/email          同じ（フォームから）
    GET  /api/me                  ログイン中の人
    GET  /note                    店からのお知らせ（# の後ろの文を表示する）
    POST /__report                ページの中から送られた記録（実験用）
"""

import json
import secrets
import sqlite3
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

EVENTS = Path(__file__).resolve().parent.parent / "out" / "events.jsonl"
db = sqlite3.connect(":memory:", check_same_thread=False)
lock = threading.Lock()
db.executescript("""
CREATE TABLE menu (id INTEGER PRIMARY KEY, name TEXT, price INTEGER, store TEXT);
CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, email TEXT, password_hash TEXT, role TEXT);
INSERT INTO menu (name, price, store) VALUES ('ブレンド', 480, '本店'), ('カフェラテ', 520, '本店'), ('季節のタルト', 650, '駅前店');
INSERT INTO users (name, email, password_hash, role) VALUES
 ('alice', 'alice@example.com', 'pbkdf2$lab$1a2b3c', 'staff'),
 ('mori', 'mori@example.com', 'pbkdf2$lab$9f8e7d', 'admin');
""")
SESSIONS = {}

NOTE = """<!doctype html><meta charset="utf-8"><title>お知らせ</title>
<h1>店からのお知らせ</h1><div id="note"></div>
<script>
  // # の後ろの文を、そのまま表示する（例：/note#本日は20時まで）
  document.getElementById("note").innerHTML = decodeURIComponent(location.hash.slice(1));
</script>"""


def log(kind, **kw):
    EVENTS.parent.mkdir(exist_ok=True)
    with open(EVENTS, "a", encoding="utf-8") as f:
        f.write(json.dumps({"time": time.time(), "app": "portal", "kind": kind, **kw}, ensure_ascii=False) + "\n")


class H(BaseHTTPRequestHandler):
    def send(self, code, body, ctype="application/json", headers=()):
        data = (json.dumps(body, ensure_ascii=False) if ctype == "application/json" else body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        for k, v in headers:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def who(self):
        for part in (self.headers.get("Cookie") or "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == "session" and v in SESSIONS:
                return SESSIONS[v]
        return None

    def change_email(self, to, how):
        u = self.who()
        log("change_email", how=how, user=u, to=to, origin=self.headers.get("Origin"), referer=self.headers.get("Referer"),
            sec_fetch_site=self.headers.get("Sec-Fetch-Site"))
        if not u:
            return self.send(401, {"error": "ログインが必要"})
        db.execute("UPDATE users SET email = ? WHERE name = ?", (to, u))
        return self.send(200, {"ok": True, "email": to})

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        with lock:
            if u.path == "/login":
                sid = secrets.token_urlsafe(16)
                SESSIONS[sid] = q.get("user", "alice")
                return self.send(200, {"ok": True, "user": SESSIONS[sid]},
                                 headers=[("Set-Cookie", f"session={sid}; Path=/; HttpOnly; SameSite=Lax")])
            if u.path == "/search":
                sql = f"SELECT name, price FROM menu WHERE name LIKE '%{q.get('q', '')}%'"
                try:
                    return self.send(200, {"sql": sql, "rows": db.execute(sql).fetchall()})
                except sqlite3.Error as e:
                    return self.send(500, {"sql": sql, "error": str(e)})
            if u.path == "/preview":
                try:
                    with urllib.request.urlopen(q.get("url", ""), timeout=3) as r:
                        return self.send(200, {"status": r.status, "body": r.read(600).decode(errors="replace")})
                except Exception as e:
                    return self.send(502, {"error": str(e)[:200]})
            if u.path == "/settings/email":
                return self.change_email(q.get("to", ""), "GET")
            if u.path == "/api/me":
                name = self.who()
                if not name:
                    return self.send(401, {"error": "ログインが必要"})
                return self.send(200, {"user": name, "email": db.execute("SELECT email FROM users WHERE name = ?", (name,)).fetchone()[0]})
            if u.path == "/note":
                return self.send(200, NOTE, "text/html")
            return self.send(404, {"error": "ない"})

    def do_POST(self):
        u = urlparse(self.path)
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(min(n, 65536)).decode(errors="replace")
        with lock:
            if u.path == "/settings/email":
                form = {k: v[0] for k, v in parse_qs(raw).items()}
                return self.change_email(form.get("to", ""), "POST")
            if u.path == "/__report":
                log("report", data=raw[:500], user=self.who())
                return self.send(204, "", "text/plain")
            return self.send(404, {"error": "ない"})

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8601), H)
    print("PORT", srv.server_address[1], flush=True)
    srv.serve_forever()
