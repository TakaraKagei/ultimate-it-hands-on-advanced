"""09-03 の実験で守る、小さな注文のサイト。要求を1行ずつ JSON で /log/http.jsonl に書く。"""

import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

LOG = open("/log/http.jsonl", "a", buffering=1)


class H(BaseHTTPRequestHandler):
    def _done(self, status, body=b"ok\n"):
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        u = urlsplit(self.path)
        LOG.write(json.dumps({"t": round(time.time(), 3), "ip": self.client_address[0], "method": self.command,
                              "path": u.path, "query": u.query, "ua": self.headers.get("User-Agent", ""),
                              "status": status}) + "\n")

    def do_GET(self):
        self._done(200 if self.path.split("?")[0] in ("/", "/menu") else 404)

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        self.rfile.read(n)
        self._done(401 if self.path == "/login" else 404)

    def log_message(self, *a):
        pass


ThreadingHTTPServer(("0.0.0.0", 80), H).serve_forever()
