"""A01-ARCH-003-H2 模範解答：再試行の待ち時間と、たくさんの利用者が一度に再試行したときの様子。"""

import heapq
import random


def backoff(attempt, base, cap):
    """attempt 回目（0 から）の失敗のあとに待つ秒：base × 2^attempt。cap で頭打ち。"""
    return min(cap, base * 2 ** attempt)


def full_jitter(attempt, base, cap, rnd=random):
    """0 から backoff(attempt) までの一様な乱数。"""
    return rnd.uniform(0, backoff(attempt, base, cap))


def simulate(clients, capacity, strategy, base=0.1, cap=10.0, tick=0.1, seed=1, max_time=600):
    """全員が 0 秒に 1 回目を送る。サーバーは tick 秒ごとに capacity 件だけ受けて、残りは失敗させる。
    strategy：immediate（tick 秒後にすぐ）・backoff・full_jitter。
    戻り値：{"calls": 全部の呼び出し, "done_at": 最後の人が成功した秒, "left": max_time までに終わらなかった人,
    "per_tick": tick ごとの呼び出し}。"""
    rnd = random.Random(seed)
    q = [(0.0, rnd.random(), i, 0) for i in range(clients)]   # (時刻, 同時のときの順, 人, 失敗した回数)
    heapq.heapify(q)
    calls, done_at, per_tick = 0, 0.0, []
    t = 0.0
    while q and t <= max_time:
        arrivals = []
        while q and q[0][0] < t + tick - 1e-9:
            arrivals.append(heapq.heappop(q))
        per_tick.append(len(arrivals))
        calls += len(arrivals)
        rnd.shuffle(arrivals)
        for k, (_, _, who, fails) in enumerate(arrivals):
            if k < capacity:
                done_at = t + tick
                continue
            if strategy == "immediate":
                wait = tick
            elif strategy == "backoff":
                wait = backoff(fails, base, cap)
            elif strategy == "full_jitter":
                wait = full_jitter(fails, base, cap, rnd)
            else:
                raise ValueError(strategy)
            heapq.heappush(q, (t + tick + wait, rnd.random(), who, fails + 1))
        t += tick
    return {"calls": calls, "done_at": round(done_at, 1), "left": len(q), "per_tick": per_tick}
