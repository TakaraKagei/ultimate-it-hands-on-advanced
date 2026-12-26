"""店舗管理の API（共通の部分）。認可だけを、穴のある版・直した版で差しかえる。

    GET  /stores/{sid}/sales          sales:read
    GET  /orders/{oid}                order:read
    POST /orders/{oid}/refund         order:refund
    GET  /employees/{eid}/salary      employee:read_salary
    PUT  /stores/{sid}/menu           menu:update
"""

import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from data import USERS, resource

ROUTES = [("GET", r"/stores/(\w+)/sales", "sales:read", "store"), ("GET", r"/orders/(\w+)", "order:read", "order"),
          ("POST", r"/orders/(\w+)/refund", "order:refund", "order"),
          ("GET", r"/employees/(\w+)/salary", "employee:read_salary", "employee"),
          ("PUT", r"/stores/(\w+)/menu", "menu:update", "store")]


def make_handler(allowed):
    class H(BaseHTTPRequestHandler):
        def reply(self, code, body):
            data = json.dumps(body, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def handle_any(self, method):
            n = int(self.headers.get("Content-Length") or 0)
            if n:
                self.rfile.read(min(n, 65536))
            user = USERS.get((self.headers.get("Authorization") or "").removeprefix("Bearer "))
            if not user:
                return self.reply(401, {"error": "ログインが必要"})
            for m, pat, action, kind in ROUTES:
                g = re.fullmatch(pat, self.path)
                if m == method and g:
                    res = resource(kind, g.group(1))
                    if res is None:
                        return self.reply(404, {"error": "ない"})
                    ok, why = allowed(user, action, res, self.headers)
                    return self.reply(200 if ok else 403, {"action": action, "allowed": ok, "why": why})
            return self.reply(404, {"error": "ない"})

        def do_GET(self):
            self.handle_any("GET")

        def do_POST(self):
            self.handle_any("POST")

        def do_PUT(self):
            self.handle_any("PUT")

        def log_message(self, *a):
            pass
    return H


def serve(allowed, port):
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(allowed))
    print("PORT", srv.server_address[1], flush=True)
    srv.serve_forever()
