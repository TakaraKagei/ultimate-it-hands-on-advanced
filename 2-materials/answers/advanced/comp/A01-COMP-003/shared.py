"""A01-COMP-003-H2 模範解答：スレッドで同じものを触るときの、こわれ方と守り方。"""

import asyncio
import threading


def _run(target, n_threads, *args):
    ts = [threading.Thread(target=target, args=args) for _ in range(n_threads)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()


def count_unsafe(n_threads, n_each):
    """鍵なしで、みんなで 1 つの数を増やす。"""
    box = {"n": 0}

    def work():
        for _ in range(n_each):
            box["n"] += 1
    _run(work, n_threads)
    return box["n"]


def count_locked(n_threads, n_each):
    box = {"n": 0}
    lock = threading.Lock()

    def work():
        for _ in range(n_each):
            with lock:
                box["n"] += 1
    _run(work, n_threads)
    return box["n"]


def count_local(n_threads, n_each):
    """それぞれが自分の分を数え、最後に 1 回だけ鍵をかけて足す。"""
    box = {"n": 0}
    lock = threading.Lock()

    def work():
        mine = 0
        for _ in range(n_each):
            mine += 1
        with lock:
            box["n"] += mine
    _run(work, n_threads)
    return box["n"]


class Account:
    def __init__(self, id, balance):
        self.id, self.balance = id, balance
        self.lock = threading.Lock()


def transfer(a, b, amount):
    """a から b へ移す。2 つの鍵を、いつも id の小さい順にとる（デッドロックを防ぐ）。"""
    first, second = (a, b) if a.id < b.id else (b, a)
    with first.lock:
        with second.lock:
            a.balance -= amount
            b.balance += amount


def run_transfers(accounts, plan, n_threads):
    """plan は (from の番号, to の番号, 金額) のリスト。n_threads で分けて流す。"""
    chunks = [plan[i::n_threads] for i in range(n_threads)]

    def work(chunk):
        for f, t, amt in chunk:
            transfer(accounts[f], accounts[t], amt)
    ts = [threading.Thread(target=work, args=(c,)) for c in chunks]
    for t in ts:
        t.start()
    for t in ts:
        t.join(timeout=10)
    return not any(t.is_alive() for t in ts)


def fetch_all(afn, items, timeout, limit=20):
    """同時に limit 個まで。timeout 秒で返らないものは諦める。({item: 結果}, [諦めた item]) を返す。"""
    async def main():
        sem = asyncio.Semaphore(limit)

        async def one(x):
            async with sem:
                try:
                    return x, await asyncio.wait_for(afn(x), timeout)
                except TimeoutError:
                    return x, None
        pairs = await asyncio.gather(*(one(x) for x in items))
        ok = {x: r for x, r in pairs if r is not None}
        return ok, [x for x, r in pairs if r is None]
    return asyncio.run(main())
