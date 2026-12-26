"""リージョンのあいだの回線のつもりの、遅れを入れる TCP の中継。 python wan.py 待つポート 宛先 宛先のポート 片道の遅れ（ミリ秒）"""

import asyncio
import sys
import time

PORT, HOST, DPORT, DELAY = int(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4]) / 1000


async def pipe(reader, writer):
    q = asyncio.Queue()

    async def send():
        while True:
            due, data = await q.get()
            if data is None:
                break
            await asyncio.sleep(max(0, due - time.monotonic()))
            writer.write(data)
            await writer.drain()
        writer.close()

    task = asyncio.create_task(send())
    try:
        while data := await reader.read(65536):
            await q.put((time.monotonic() + DELAY, data))
    finally:
        await q.put((0, None))
        await task


async def handle(r1, w1):
    r2, w2 = await asyncio.open_connection(HOST, DPORT)
    await asyncio.gather(pipe(r1, w2), pipe(r2, w1), return_exceptions=True)


async def main():
    server = await asyncio.start_server(handle, "0.0.0.0", PORT)
    async with server:
        await server.serve_forever()


asyncio.run(main())
