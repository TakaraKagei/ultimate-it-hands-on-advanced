"""練習用の 5 つのサービス（12-02）。127.0.0.1 だけで動く。

    python lab/services.py <gateway|order|inventory|pricing|payment> <ポート> <out のフォルダ>

gateway → order → inventory（品物ごとに在庫の DB を引く）→ pricing（値段）
                → payment（本物の OpenTelemetry の SDK でトレースする。ときどき不正チェックが遅い・失敗する）
inventory は pricing を呼ぶときに、traceparent を付け忘れている（わざと）。
"""

import json
import random
import sys
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).parent))
from tracing import Tracer  # noqa: E402

ROLE, PORT, OUT = sys.argv[1], int(sys.argv[2]), sys.argv[3]
PORTS = {"gateway": 8711, "order": 8712, "inventory": 8713, "payment": 8714, "pricing": 8715}
RNG = random.Random(PORT)


def call(url, headers):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=5) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


if ROLE == "payment":
    # ---- 本物の OpenTelemetry の SDK。書き出す形だけ、手作りのトレーサーとそろえる
    from opentelemetry import trace
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor, SpanExporter, SpanExportResult
    from opentelemetry.trace import SpanKind, Status, StatusCode
    from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

    class JsonExporter(SpanExporter):
        def export(self, spans):
            with open(f"{OUT}/spans-payment.jsonl", "a", encoding="utf-8") as f:
                for s in spans:
                    f.write(json.dumps({"trace_id": format(s.context.trace_id, "032x"), "span_id": format(s.context.span_id, "016x"),
                                        "parent_id": format(s.parent.span_id, "016x") if s.parent else None, "service": "payment",
                                        "name": s.name, "kind": s.kind.name.lower(), "start_ns": s.start_time, "end_ns": s.end_time,
                                        "attrs": dict(s.attributes), "status": "error" if s.status.status_code == StatusCode.ERROR else "ok",
                                        "sdk": "opentelemetry"}) + "\n")
            return SpanExportResult.SUCCESS

    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(JsonExporter()))
    otel = provider.get_tracer("payment")
    PROP = TraceContextTextMapPropagator()
else:
    T = Tracer(ROLE, OUT)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        q = {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}
        if ROLE == "payment":
            return self.payment(q)
        parent = Tracer.extract(self.headers)
        with T.span(f"GET {urlsplit(self.path).path}", kind="server", parent=parent) as s:
            code, body = getattr(self, ROLE)(q, s)
            s["attrs"]["http.status_code"] = code
            if code >= 500:
                s["status"] = "error"
        self.reply(code, body)

    def gateway(self, q, s):
        with T.span("call order", kind="client"):
            code, body = call(f"http://127.0.0.1:{PORTS['order']}/orders?id={q['id']}&items={q['items']}", T.inject({}))
        if code >= 500:
            T.log("error", "注文に失敗", order_id=q["id"], upstream=code)
        return code, body

    def order(self, q, s):
        with T.span("db: insert order", kind="client", db="orders"):
            time.sleep(0.004)
        with T.span("call inventory", kind="client"):
            c1, b1 = call(f"http://127.0.0.1:{PORTS['inventory']}/reserve?items={q['items']}", T.inject({}))
        with T.span("call payment", kind="client"):
            c2, b2 = call(f"http://127.0.0.1:{PORTS['payment']}/charge?amount={b1.get('total', 0)}", T.inject({}))
        if c2 >= 500:
            T.log("error", "支払いに失敗", order_id=q["id"], reason=b2.get("error"))
            return 502, {"error": "payment"}
        T.log("info", "注文を受けた", order_id=q["id"], items=int(q["items"]))
        return 200, {"ok": True}

    def inventory(self, q, s):
        total = 0
        for i in range(int(q["items"])):                       # 品物ごとに 1 回ずつ DB を引く（N+1）
            with T.span("db: select stock", kind="client", db="stock", item=i):
                time.sleep(0.008)
        with T.span("call pricing", kind="client"):
            _, b = call(f"http://127.0.0.1:{PORTS['pricing']}/price?items={q['items']}", {})   # traceparent を付け忘れ
            total = b["total"]
        return 200, {"total": total}

    def pricing(self, q, s):
        with T.span("calc price"):
            time.sleep(0.003)
        return 200, {"total": 480 * int(q["items"])}

    def payment(self, q):
        ctx = PROP.extract({k.lower(): v for k, v in self.headers.items()})   # 名前は小文字で探される
        with otel.start_as_current_span("GET /charge", context=ctx, kind=SpanKind.SERVER) as sp:
            with otel.start_as_current_span("fraud check", kind=SpanKind.CLIENT) as fc:
                r = RNG.random()
                slow = r < 0.10
                time.sleep(RNG.uniform(0.3, 0.5) if slow else 0.012)
                fc.set_attribute("fraud.slow", slow)
            if r < 0.02:
                sp.set_status(Status(StatusCode.ERROR))
                sp.set_attribute("http.status_code", 502)
                return self.reply(502, {"error": "fraud service timeout"})
            sp.set_attribute("http.status_code", 200)
        self.reply(200, {"ok": True})


ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
