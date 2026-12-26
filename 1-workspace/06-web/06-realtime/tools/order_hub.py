"""注文の状況を、店に知らせるサーバー（練習用、asyncio）。あなたの wsframe.py と sse.py を使う。

    python3 tools/order_hub.py 9000 [--rate 2] [--heartbeat 15] [--no-resume]

  厨房のまね：1秒に rate 件くらい、注文の状況が変わる（{"id", "order", "status", "t"}）

  GET /poll?since=N        N より新しい知らせを、すぐ JSON で返す
  GET /longpoll?since=N    新しい知らせが出るまで（最大25秒）待ってから返す
  GET /events              SSE。Last-Event-ID があれば、その続きから送る（ないとき・--no-resume なら、今から）
  GET /ws?since=N          WebSocket（since がなければ、今から）。知らせを1つずつテキストのフレームで送る。ping には pong を返す
  GET /stats               ここまでに送ったバイト・リクエスト・つないでいる数
"""

import asyncio
import json
import random
import sys
import time
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import sse  # noqa: E402
import wsframe  # noqa: E402

EVENTS = []
NEW = None
STATS = {"requests": 0, "bytes_out": 0, "open": 0, "max_open": 0}
CFG = {"rate": 2.0, "heartbeat": 15.0, "resume": True}
STATUSES = ["受付", "調理中", "できあがり", "受け渡し"]


def since(n):
    return [e for e in EVENTS if e["id"] > n]


async def kitchen():
    global NEW
    rng = random.Random(3)
    while True:
        await asyncio.sleep(rng.expovariate(CFG["rate"]))
        e = {"id": len(EVENTS) + 1, "order": f"A{rng.randrange(1000):03d}", "status": rng.choice(STATUSES),
             "t": time.time()}
        EVENTS.append(e)
        NEW.set()
        NEW = asyncio.Event()


async def write(w, data):
    w.write(data)
    STATS["bytes_out"] += len(data)
    await w.drain()


def head(status, ctype, extra="", length=None):
    h = f"HTTP/1.1 {status}\r\nContent-Type: {ctype}\r\nCache-Control: no-store\r\n{extra}"
    if length is not None:
        h += f"Content-Length: {length}\r\n"
    return (h + "\r\n").encode()


async def handle(r, w):
    STATS["requests"] += 1
    STATS["open"] += 1
    STATS["max_open"] = max(STATS["max_open"], STATS["open"])
    try:
        line = (await r.readline()).decode()
        hd = {}
        while True:
            x = (await r.readline()).decode().strip()
            if not x:
                break
            k, _, v = x.partition(":")
            hd[k.strip().lower()] = v.strip()
        u = urlparse(line.split(" ")[1] if " " in line else "/")
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        n = int(q.get("since", 0))
        if u.path in ("/poll", "/stats"):
            body = json.dumps(since(n) if u.path == "/poll" else STATS, ensure_ascii=False).encode()
            await write(w, head("200 OK", "application/json", "Connection: close\r\n", len(body)) + body)
        elif u.path == "/longpoll":
            if not since(n):
                try:
                    await asyncio.wait_for(NEW.wait(), 25)
                except asyncio.TimeoutError:
                    pass
            body = json.dumps(since(n), ensure_ascii=False).encode()
            await write(w, head("200 OK", "application/json", "Connection: close\r\n", len(body)) + body)
        elif u.path == "/events":
            await sse_stream(w, hd)
        elif u.path == "/ws":
            await ws_stream(r, w, hd, n if "since" in q else len(EVENTS))
        else:
            await write(w, head("404 Not Found", "text/plain", "Connection: close\r\n", 0))
    except (ConnectionError, asyncio.IncompleteReadError, wsframe.ProtocolError):
        pass
    finally:
        STATS["open"] -= 1
        w.close()


async def sse_stream(w, hd):
    given = hd.get("last-event-id", "")
    last = int(given) if CFG["resume"] and given.isdigit() else len(EVENTS)  # なければ、今から
    await write(w, head("200 OK", "text/event-stream"))
    await write(w, sse.format_event("hello", event="ready", retry=1000).encode())
    beat = time.time()
    while True:
        for e in since(last):
            await write(w, sse.format_event(json.dumps(e, ensure_ascii=False), id=e["id"]).encode())
            last = e["id"]
        try:
            await asyncio.wait_for(NEW.wait(), max(0.1, CFG["heartbeat"] - (time.time() - beat)))
        except asyncio.TimeoutError:
            await write(w, sse.comment("keep-alive").encode())
            beat = time.time()


async def ws_stream(r, w, hd, last):
    if hd.get("upgrade", "").lower() != "websocket" or "sec-websocket-key" not in hd:
        await write(w, head("400 Bad Request", "text/plain", "Connection: close\r\n", 0))
        return
    await write(w, ("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                    f"Sec-WebSocket-Accept: {wsframe.accept_key(hd['sec-websocket-key'])}\r\n\r\n").encode())
    buf = bytearray()

    async def reader():
        while True:
            chunk = await r.read(4096)
            if not chunk:
                return
            buf.extend(chunk)
            while True:
                got = wsframe.decode_frame(buf, require_mask=True)
                if got is None:
                    break
                f, used = got
                del buf[:used]
                if f["opcode"] == wsframe.PING:
                    await write(w, wsframe.encode_frame(wsframe.PONG, f["payload"]))
                elif f["opcode"] == wsframe.CLOSE:
                    await write(w, wsframe.encode_frame(wsframe.CLOSE, wsframe.close_payload(1000)))
                    return

    rt = asyncio.create_task(reader())
    try:
        while not rt.done():
            for e in since(last):
                await write(w, wsframe.encode_frame(wsframe.TEXT, json.dumps(e, ensure_ascii=False)))
                last = e["id"]
            done, _ = await asyncio.wait({rt, asyncio.create_task(NEW.wait())}, timeout=CFG["heartbeat"],
                                         return_when=asyncio.FIRST_COMPLETED)
            if not done:
                await write(w, wsframe.encode_frame(wsframe.PING, b"hb"))
    finally:
        rt.cancel()


async def main(port, *opts):
    global NEW
    o = list(opts)
    if "--rate" in o:
        CFG["rate"] = float(o[o.index("--rate") + 1])
    if "--heartbeat" in o:
        CFG["heartbeat"] = float(o[o.index("--heartbeat") + 1])
    CFG["resume"] = "--no-resume" not in o
    NEW = asyncio.Event()
    asyncio.create_task(kitchen())
    srv = await asyncio.start_server(handle, "127.0.0.1", int(port), limit=1 << 16)
    print(f"注文の知らせ :{port}（1秒に約{CFG['rate']}件）", flush=True)
    async with srv:
        await srv.serve_forever()


if __name__ == "__main__":
    asyncio.run(main(*sys.argv[1:]))
