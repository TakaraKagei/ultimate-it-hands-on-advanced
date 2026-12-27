"""A01-COMP-003-H1 模範解答：同じ仕事を、順に・スレッド・プロセス・asyncio で動かす。"""

import asyncio
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor


def run_serial(fn, items):
    return [fn(x) for x in items]


def run_threads(fn, items, workers):
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(fn, items))


def run_processes(fn, items, workers):
    """fn はモジュールの一番外で定義した関数にする（別のプロセスへ送るため）。"""
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(fn, items))


def run_async(afn, items, limit):
    """同時に limit 個まで afn を動かし、items の順に結果を返す。"""
    async def main():
        sem = asyncio.Semaphore(limit)

        async def one(x):
            async with sem:
                return await afn(x)
        return await asyncio.gather(*(one(x) for x in items))
    return asyncio.run(main())


def amdahl(p, n):
    """全体のうち割合 p だけを n 並列にできるときの、速さの倍率。"""
    return 1 / ((1 - p) + p / n)


def timed(fn, *args, **kwargs):
    """(かかった秒, 結果)"""
    t = time.perf_counter()
    r = fn(*args, **kwargs)
    return time.perf_counter() - t, r
