"""40 店の「店のサーバー」のまね（作り物）。待ち時間は、本物の通信の代わりに sleep で作る。

    from tools.stores import fetch, afetch, STORES, crunch

fetch(store)   … 店のサーバーに売上を聞く（80〜150 ミリ秒かかる。待っているあいだ CPU は使わない）
afetch(store)  … 同じことを asyncio で
crunch(store)  … 届いた売上の明細を、Python だけで集計する（CPU を使う。1 回 0.2 秒ほど）
SLOW           … この店のサーバーは、たまに 3 秒かかる
"""

import asyncio
import random
import time

STORES = list(range(1, 41))
SLOW = 17


def latency(store):
    return 0.08 + (store * 37 % 71) / 1000


def _sales(store):
    rng = random.Random(store)
    return sum(rng.randrange(500, 3000) for _ in range(200))


def fetch(store, slow=False):
    time.sleep(3.0 if slow and store == SLOW else latency(store))
    return {"store": store, "sales": _sales(store)}


async def afetch(store, slow=False):
    await asyncio.sleep(3.0 if slow and store == SLOW else latency(store))
    return {"store": store, "sales": _sales(store)}


def crunch(store, rounds=12_000_000):
    """明細のチェックサムを、Python の足し算とかけ算だけで計算する（CPU を使う仕事）。"""
    x = store
    for _ in range(rounds):
        x = (x * 31 + 7) & 255
    return x
