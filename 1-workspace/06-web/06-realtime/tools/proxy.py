"""店と本店のあいだの中継のまね（TCP）。

    python3 tools/proxy.py 8000 9000 [--cut 5] [--buffer 4096]

  --cut S       S 秒ごとに、全部の接続を切る（電波の悪い店のつもり）
  --buffer N    本店からの返事を、N バイトたまるまで店に渡さない（ためこむ中継のつもり）
"""

import asyncio
import sys
import time

CFG = {"cut": 0.0, "buffer": 0}
CONNS = set()


async def pipe(r, w, buffered):
    pending = b""
    try:
        while True:
            data = await r.read(65536)
            if not data:
                break
            if buffered:
                pending += data
                if len(pending) < CFG["buffer"]:
                    continue
                data, pending = pending, b""
            w.write(data)
            await w.drain()
        if pending:
            w.write(pending)  # 終わりには、たまっている分を渡す
            await w.drain()
    except (ConnectionError, OSError):
        pass
    finally:
        w.close()


async def handle(cr, cw, upstream):
    try:
        ur, uw = await asyncio.open_connection("127.0.0.1", upstream)
    except OSError:
        cw.close()
        return
    pair = (cw, uw)
    CONNS.add(pair)
    await asyncio.gather(pipe(cr, uw, False), pipe(ur, cw, CFG["buffer"] > 0))
    CONNS.discard(pair)


async def cutter():
    while True:
        await asyncio.sleep(CFG["cut"])
        for cw, uw in list(CONNS):
            cw.transport.abort()
            uw.transport.abort()


async def main(port, upstream, *opts):
    o = list(opts)
    if "--cut" in o:
        CFG["cut"] = float(o[o.index("--cut") + 1])
    if "--buffer" in o:
        CFG["buffer"] = int(o[o.index("--buffer") + 1])
    if CFG["cut"]:
        asyncio.create_task(cutter())
    srv = await asyncio.start_server(lambda r, w: handle(r, w, int(upstream)), "127.0.0.1", int(port))
    print(f"中継 :{port} → :{upstream}（切る間隔 {CFG['cut']} 秒、ためる {CFG['buffer']} バイト）", flush=True)
    async with srv:
        await srv.serve_forever()


if __name__ == "__main__":
    asyncio.run(main(*sys.argv[1:]))
