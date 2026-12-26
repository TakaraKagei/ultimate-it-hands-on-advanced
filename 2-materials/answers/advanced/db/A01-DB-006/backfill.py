"""大きな表の値を、小さなまとまりに分けて書き移す（A01-DB-006-H2 の模範解答）。"""

import time
from dataclasses import dataclass, field


def ranges(lo, hi, size):
    """lo 以上 hi 以下の id を、size ずつの [始まり, 終わり) に分ける。"""
    if size < 1:
        raise ValueError("size は 1 以上")
    out = []
    start = lo
    while start <= hi:
        end = min(start + size, hi + 1)
        out.append((start, end))
        start = end
    return out


def next_size(size, sec, target, low=100, high=100_000):
    """1回の時間が target 秒に近づくように、次の size を決める（一度に 0.5〜2 倍まで）。"""
    if sec <= 0:
        factor = 2.0
    else:
        factor = max(0.5, min(2.0, target / sec))
    return max(low, min(high, round(size * factor)))


def eta(done, total, elapsed):
    """ここまでの速さが続くとして、残りの秒数。"""
    if done <= 0:
        raise ValueError("まだ1行も終わっていない")
    return elapsed / done * max(0, total - done)


@dataclass
class Report:
    batches: int = 0
    rows: int = 0
    seconds: float = 0.0
    slowest: float = 0.0
    sizes: list = field(default_factory=list)


def run(execute, lo, hi, size, target=None, pause=0.0, sleep=time.sleep, clock=time.perf_counter, on_batch=None):
    """execute(始まり, 終わり) を順に呼ぶ。target を決めたら、まとまりの大きさを毎回調整する。"""
    rep = Report()
    t_all = clock()
    start = lo
    while start <= hi:
        end = min(start + size, hi + 1)
        t0 = clock()
        n = execute(start, end)
        sec = clock() - t0
        rep.batches += 1
        rep.rows += n
        rep.slowest = max(rep.slowest, sec)
        rep.sizes.append(end - start)
        if on_batch:
            on_batch(start, end, n, sec)
        if target:
            size = next_size(size, sec, target)
        start = end
        if pause and start <= hi:
            sleep(pause)
    rep.seconds = clock() - t_all
    return rep
