"""店のまね。決まったやり方で知らせを受け取り、届くまでの遅れ・バイト・リクエストの数を測る。

    python3 tools/stores.py 9000 poll|longpoll|sse|ws 50 30 [--interval 2] [--resume|--no-resume]

  50店、30秒。poll は interval 秒ごとに聞く。sse・ws は切れたらつなぎ直す。
  --no-resume：つなぎ直すとき、最後に受け取った番号を送らない（SSE なら Last-Event-ID なし、ws なら since なし）

結果を1行の JSON で出す：events（受け取った知らせの延べ数）・missed（取りこぼした延べ数）・dup・
p50/p95/max（出てから届くまで、ミリ秒）・requests・bytes_in・reconnects
"""

import asyncio
import codecs
import json
import os
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import sse  # noqa: E402
import wsframe  # noqa: E402

R = {"lat": [], "events": 0, "dup": 0, "requests": 0, "bytes": 0, "reconnects": 0}


async def request(port, path, headers=""):
    r, w = await asyncio.open_connection("127.0.0.1", port, limit=1 << 20)
    w.write(f"GET {path} HTTP/1.1\r\nHost: x\r\n{headers}\r\n".encode())
    await w.drain()
    R["requests"] += 1
    return r, w


async def read_head(r):
    raw = b""
    while not raw.endswith(b"\r\n\r\n"):
        b = await r.read(1)
        if not b:
            raise ConnectionError
        raw += b
    R["bytes"] += len(raw)
    return raw.decode()


def got(seen, e):
    if e["id"] in seen:
        R["dup"] += 1
        return
    seen.add(e["id"])
    R["events"] += 1
    R["lat"].append((time.time() - e["t"]) * 1000)


async def poller(port, end, interval, long, seen, first):
    last = first
    while time.time() < end:
        t0 = time.time()
        try:
            r, w = await request(port, f"/{'longpoll' if long else 'poll'}?since={last}")
            await read_head(r)
            body = await r.read()
            R["bytes"] += len(body)
            w.close()
            for e in json.loads(body):
                got(seen, e)
                last = max(last, e["id"])
        except (ConnectionError, OSError, ValueError):
            await asyncio.sleep(0.5)
        if not long:
            await asyncio.sleep(max(0, interval - (time.time() - t0)))


async def sse_client(port, end, resume, seen, first):
    p = sse.SSEParser()
    p.last_id = str(first)
    while time.time() < end:
        dec = codecs.getincrementaldecoder("utf-8")()  # 日本語の途中で区切られても読めるように
        try:
            hdr = f"Last-Event-ID: {p.last_id}\r\n" if resume and p.last_id else ""
            r, w = await request(port, "/events", hdr)
            await read_head(r)
            while time.time() < end:
                chunk = await asyncio.wait_for(r.read(4096), max(0.1, end - time.time()))
                if not chunk:
                    raise ConnectionError
                R["bytes"] += len(chunk)
                for ev in p.feed(dec.decode(chunk)):
                    if ev["type"] == "message":
                        got(seen, json.loads(ev["data"]))
            w.close()
        except (ConnectionError, OSError, asyncio.TimeoutError):
            if time.time() < end:
                R["reconnects"] += 1
                await asyncio.sleep((p.retry or 1000) / 1000)


async def ws_client(port, end, resume, seen, first):
    last = first
    while time.time() < end:
        try:
            q = f"?since={last}" if resume else ""
            r, w = await request(port, "/ws" + q, "Upgrade: websocket\r\nConnection: Upgrade\r\n"
                                 "Sec-WebSocket-Version: 13\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n")
            await read_head(r)
            buf = bytearray()
            while time.time() < end:
                chunk = await asyncio.wait_for(r.read(4096), max(0.1, end - time.time()))
                if not chunk:
                    raise ConnectionError
                R["bytes"] += len(chunk)
                buf.extend(chunk)
                while (x := wsframe.decode_frame(buf)) is not None:
                    f, used = x
                    del buf[:used]
                    if f["opcode"] == wsframe.TEXT:
                        e = json.loads(f["payload"])
                        got(seen, e)
                        last = max(last, e["id"])
                    elif f["opcode"] == wsframe.PING:
                        w.write(wsframe.encode_frame(wsframe.PONG, f["payload"], os.urandom(4)))
            w.write(wsframe.encode_frame(wsframe.CLOSE, wsframe.close_payload(1000), os.urandom(4)))
            w.close()
        except (ConnectionError, OSError, asyncio.TimeoutError):
            if time.time() < end:
                R["reconnects"] += 1
                await asyncio.sleep(1.0)


async def fetch(port, n):
    """測るための問い合わせ（中継に切られたら、やり直す）。"""
    for _ in range(20):
        try:
            r, w = await asyncio.open_connection("127.0.0.1", port)
            w.write(f"GET /poll?since={n} HTTP/1.1\r\nHost: x\r\n\r\n".encode())
            raw = await r.read()
            return json.loads(raw.split(b"\r\n\r\n", 1)[1])
        except (ConnectionError, OSError, ValueError, IndexError):
            await asyncio.sleep(0.2)
    raise SystemExit("サーバーから答えがありません")


async def main(port, mode, n, secs, *opts):
    o = list(opts)
    interval = float(o[o.index("--interval") + 1]) if "--interval" in o else 2.0
    resume = "--no-resume" not in o
    port = int(port)
    first = max([e["id"] for e in await fetch(port, 0)] or [0])
    t_start = time.time()
    end = t_start + float(secs)
    seens = [set() for _ in range(int(n))]
    if mode in ("poll", "longpoll"):
        tasks = [poller(port, end, interval, mode == "longpoll", s, first) for s in seens]
    elif mode == "sse":
        tasks = [sse_client(port, end, resume, s, first) for s in seens]
    else:
        tasks = [ws_client(port, end, resume, s, first) for s in seens]
    await asyncio.gather(*tasks)
    await asyncio.sleep(0.2)
    produced = [e["id"] for e in await fetch(port, first) if e["t"] < end - 3]
    missed = sum(1 for s in seens for i in produced if i not in s)
    lat = sorted(R["lat"]) or [0]
    q = statistics.quantiles(lat, n=100) if len(lat) > 1 else [lat[0]] * 99
    print(json.dumps({"mode": mode, "stores": int(n), "resume": resume, "produced": len(produced),
                      "events": R["events"], "missed": missed, "dup": R["dup"],
                      "p50": round(q[49], 1), "p95": round(q[94], 1), "max": round(lat[-1], 1),
                      "requests": R["requests"], "bytes_in": R["bytes"], "reconnects": R["reconnects"]}))


if __name__ == "__main__":
    asyncio.run(main(*sys.argv[1:]))
