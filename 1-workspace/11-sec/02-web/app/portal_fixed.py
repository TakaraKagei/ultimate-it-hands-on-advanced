"""店舗ポータルの直した版（黒田さんの診断を受けて直した。教材用）。

    python portal_fixed.py [ポート]

直したところ：
- 検索：SQL に値を ? で渡す（LIKE の % と _ も、ただの文字として扱う）
- 写真の取り込み：https で、決めたホストだけ。転送（リダイレクト）はたどらない
- メールの変更：GET では変えない。POST に、ログインと結びついた CSRF トークンと、Origin の確認を求める
- お知らせ：文は textContent で入れる。CSP（nonce）で、ページに書いていないスクリプトを動かさない
"""

import hashlib
import hmac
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
KEY = secrets.token_bytes(32)                    # CSRF トークンの鍵（起動のたびに作る）
IMAGE_HOSTS = {"menu-images.komorebi.example"}   # 写真を取りに行ってよいホスト
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8601
ORIGINS = {f"http://localhost:{PORT}", f"http://127.0.0.1:{PORT}"}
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
<script nonce="{nonce}">
  document.getElementById("note").textContent = decodeURIComponent(location.hash.slice(1));
</script>"""
NOTE_LEGACY = """<!doctype html><meta charset="utf-8"><title>お知らせ（古い書き方）</title>
<h1>店からのお知らせ（innerHTML のまま。CSP だけで守る）</h1><div id="note"></div>
<script nonce="{nonce}">
  document.getElementById("note").innerHTML = decodeURIComponent(location.hash.slice(1));
</script>"""
SETTINGS = """<!doctype html><meta charset="utf-8"><title>設定</title>
<form method="post" action="/settings/email"><input name="to"><input type="hidden" name="csrf" value="{token}">
<button>変える</button></form>"""


def log(kind, **kw):
    EVENTS.parent.mkdir(exist_ok=True)
    with open(EVENTS, "a", encoding="utf-8") as f:
        f.write(json.dumps({"time": time.time(), "app": "portal_fixed", "kind": kind, **kw}, ensure_ascii=False) + "\n")


def token_for(sid):
    return hmac.new(KEY, sid.encode(), hashlib.sha256).hexdigest()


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

    def sid(self):
        for part in (self.headers.get("Cookie") or "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == "session" and v in SESSIONS:
                return v
        return None

    def page(self, tpl, **kw):
        nonce = secrets.token_urlsafe(16)
        csp = f"default-src 'self'; script-src 'nonce-{nonce}'; object-src 'none'; base-uri 'none'"
        return self.send(200, tpl.format(nonce=nonce, **kw), "text/html", headers=[("Content-Security-Policy", csp)])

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
                word = q.get("q", "").replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
                rows = db.execute("SELECT name, price FROM menu WHERE name LIKE ? ESCAPE '\\'", (f"%{word}%",)).fetchall()
                return self.send(200, {"rows": rows})
            if u.path == "/preview":
                url = urlparse(q.get("url", ""))
                if url.scheme != "https" or url.hostname not in IMAGE_HOSTS or url.username or url.port not in (None, 443):
                    log("preview_rejected", url=q.get("url", ""))
                    return self.send(400, {"error": "取りに行けない URL（https の決めたホストだけ）"})
                opener = urllib.request.build_opener(NoRedirect)
                try:
                    with opener.open(q["url"], timeout=3) as r:
                        return self.send(200, {"status": r.status, "type": r.headers.get("Content-Type")})
                except Exception as e:
                    return self.send(502, {"error": type(e).__name__})
            if u.path == "/settings/email":
                log("change_email_rejected", how="GET", reason="GET では変えない")
                return self.send(405, {"error": "POST で送る"}, headers=[("Allow", "POST")])
            if u.path == "/settings":
                sid = self.sid()
                if not sid:
                    return self.send(401, {"error": "ログインが必要"})
                return self.page(SETTINGS, token=token_for(sid))
            if u.path == "/api/me":
                sid = self.sid()
                if not sid:
                    return self.send(401, {"error": "ログインが必要"})
                name = SESSIONS[sid]
                return self.send(200, {"user": name, "email": db.execute("SELECT email FROM users WHERE name = ?", (name,)).fetchone()[0],
                                       "csrf": token_for(sid)})
            if u.path == "/note":
                return self.page(NOTE)
            if u.path == "/note-legacy":
                return self.page(NOTE_LEGACY)
            return self.send(404, {"error": "ない"})

    def do_POST(self):
        u = urlparse(self.path)
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(min(n, 65536)).decode(errors="replace")
        with lock:
            if u.path == "/settings/email":
                form = {k: v[0] for k, v in parse_qs(raw).items()}
                sid, origin = self.sid(), self.headers.get("Origin")
                reason = None
                if not sid:
                    reason = "ログインしていない（Cookie が来なかった）"
                elif origin not in ORIGINS:
                    reason = f"Origin が違う：{origin}"
                elif not hmac.compare_digest(form.get("csrf", ""), token_for(sid)):
                    reason = "CSRF トークンが違う"
                if reason:
                    log("change_email_rejected", how="POST", reason=reason, origin=origin,
                        sec_fetch_site=self.headers.get("Sec-Fetch-Site"))
                    return self.send(403, {"error": reason})
                db.execute("UPDATE users SET email = ? WHERE name = ?", (form.get("to", ""), SESSIONS[sid]))
                log("change_email", how="POST", user=SESSIONS[sid], to=form.get("to", ""), origin=origin)
                return self.send(200, {"ok": True})
            if u.path == "/__report":
                sid = self.sid()
                log("report", data=raw[:500], user=SESSIONS.get(sid) if sid else None)
                return self.send(204, "", "text/plain")
            return self.send(404, {"error": "ない"})

    def log_message(self, *a):
        pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    print("PORT", srv.server_address[1], flush=True)
    srv.serve_forever()
