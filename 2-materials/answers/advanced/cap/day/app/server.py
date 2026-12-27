"""A01-CAP-002-H2 模範解答：spec/openapi.json どおりの注文 API。127.0.0.1 だけで待ち受ける。"""

import json
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from app.store import Store


class Bucket:
    """利用者ごとのトークンバケット（16 章 レート制限）。"""

    def __init__(self, rate, burst):
        self.rate, self.burst = rate, burst
        self.state = {}
        self.lock = threading.Lock()

    def take(self, who):
        """通すなら 0、断るなら待つ秒（切り上げた整数）。"""
        now = time.monotonic()
        with self.lock:
            tokens, t = self.state.get(who, (self.burst, now))
            tokens = min(self.burst, tokens + (now - t) * self.rate)
            if tokens >= 1:
                self.state[who] = (tokens - 1, now)
                return 0
            self.state[who] = (tokens, now)
            return max(1, int((1 - tokens) / self.rate + 0.999))


def make_handler(store, tokens, bucket):
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def send(self, code, body, headers=None):
            data = json.dumps(body, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def error(self, code, kind, msg, headers=None):
            self.send(code, {"code": kind, "message": msg}, headers)

        def user(self):
            auth = self.headers.get("Authorization", "")
            return tokens.get(auth[7:]) if auth.startswith("Bearer ") else None

        def do_GET(self):
            m = re.fullmatch(r"/stock/([\w-]+)", self.path)
            if m:
                level = store.stock_level(m.group(1))
                if level is None:
                    return self.error(404, "not_found", "その商品はありません")
                return self.send(200, {"sku": m.group(1), "level": level})
            m = re.fullmatch(r"/orders/(\w+)", self.path)
            if m:
                who = self.user()
                if who is None:
                    return self.error(401, "unauthorized", "ログインしてください")
                order = store.get_order(who, m.group(1))
                if order is None:
                    return self.error(404, "not_found", "注文が見つかりません")
                return self.send(200, order)
            self.error(404, "not_found", "ありません")

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b""
            if self.path != "/orders":
                return self.error(404, "not_found", "ありません")
            who = self.user()
            if who is None:
                return self.error(401, "unauthorized", "ログインしてください")
            wait = bucket.take(who)
            if wait:
                return self.error(429, "too_many_requests", "混みあっています。少し待ってからもう一度",
                                  {"Retry-After": str(wait)})
            key = self.headers.get("Idempotency-Key", "")
            try:
                body = json.loads(raw or b"{}")
            except json.JSONDecodeError:
                return self.error(400, "bad_request", "JSON ではありません")
            if not (8 <= len(key) <= 64):
                return self.error(400, "bad_request", "Idempotency-Key（8〜64 文字）が要ります")
            if (not isinstance(body, dict) or set(body) != {"sku", "qty"} or not isinstance(body["sku"], str)
                    or type(body["qty"]) is not int or not 1 <= body["qty"] <= 5):
                return self.error(400, "bad_request", "sku と qty（1〜5）だけを送ってください")
            result, order = store.place_order(who, key, body["sku"], body["qty"])
            if result in ("created", "replayed"):
                return self.send(201, order)
            if result == "sold_out":
                return self.error(409, "sold_out", "売り切れました")
            if result == "no_sku":
                return self.error(409, "sold_out", "その商品はありません")
            return self.error(400, "bad_request", "同じ Idempotency-Key で、ちがう注文は送れません")

    return H


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 128    # 受け付け待ちの列（listen の backlog）。初期値の 5 では、同時の接続が切られる


def make_server(store, tokens, port=0, rate=5.0, burst=10):
    """起動はしない。server.serve_forever() を別のスレッドで呼ぶ。"""
    return Server(("127.0.0.1", port), make_handler(store, tokens, Bucket(rate, burst)))


if __name__ == "__main__":
    from pathlib import Path

    here = Path(__file__).resolve().parent.parent
    users = json.loads((here / "fixtures" / "users.json").read_text(encoding="utf-8"))
    (here / "out").mkdir(exist_ok=True)
    st = Store(here / "out" / "day.db")
    st.seed("limited-blend", 5000)
    s = make_server(st, users, port=8780)
    print("http://127.0.0.1:8780 で待ち受けています（止めるには Ctrl+C）")
    s.serve_forever()
