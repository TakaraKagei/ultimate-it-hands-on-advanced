"""手作りの小さなトレーサー（12-02）。W3C Trace Context の traceparent ヘッダーで、サービスをまたいでつなぐ。

    traceparent: 00-<trace-id 32 桁>-<parent-id 16 桁>-<flags 2 桁>

スパンは 1 行 1 つの JSON で out/spans-<サービス>.jsonl に書く。
"""

import json
import os
import re
import threading
import time
from contextlib import contextmanager

TP = re.compile(r"^00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$")


class Tracer:
    def __init__(self, service, out_dir):
        self.service = service
        self.path = os.path.join(out_dir, f"spans-{service}.jsonl")
        self.log_path = os.path.join(out_dir, f"logs-{service}.jsonl")
        self.lock = threading.Lock()
        self.local = threading.local()

    def _write(self, path, obj):
        with self.lock, open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")

    @staticmethod
    def extract(headers):
        """受け取ったヘッダーから (trace_id, 親の span_id)。なければ・形が違えば None。"""
        m = TP.match(headers.get("traceparent", "") or "")
        if not m or set(m.group(1)) == {"0"} or set(m.group(2)) == {"0"}:
            return None
        return m.group(1), m.group(2)

    def current(self):
        return getattr(self.local, "span", None)

    @contextmanager
    def span(self, name, kind="internal", parent=None, **attrs):
        """parent：(trace_id, span_id)。省くと、今のスパンの子にする。どちらもなければ、新しいトレースの最初のスパン。"""
        cur = self.current()
        if parent is None and cur:
            parent = (cur["trace_id"], cur["span_id"])
        s = {"trace_id": parent[0] if parent else os.urandom(16).hex(), "span_id": os.urandom(8).hex(),
             "parent_id": parent[1] if parent else None, "service": self.service, "name": name, "kind": kind,
             "start_ns": time.time_ns(), "attrs": attrs, "status": "ok"}
        self.local.span = s
        try:
            yield s
        except Exception as e:
            s["status"] = "error"
            s["attrs"]["error"] = type(e).__name__
            raise
        finally:
            s["end_ns"] = time.time_ns()
            self.local.span = cur
            self._write(self.path, s)

    def inject(self, headers):
        """今のスパンを、送るヘッダーに入れる。"""
        cur = self.current()
        if cur:
            headers["traceparent"] = f"00-{cur['trace_id']}-{cur['span_id']}-01"
        return headers

    def log(self, level, msg, **kv):
        cur = self.current() or {}
        self._write(self.log_path, {"t_ns": time.time_ns(), "service": self.service, "level": level, "msg": msg,
                                    "trace_id": cur.get("trace_id"), "span_id": cur.get("span_id"), **kv})
