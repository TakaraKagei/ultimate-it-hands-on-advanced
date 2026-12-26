"""関数の速さを、何度も測ってまとめる（A01-START-003-H1 の模範解答）。"""

import math
import statistics
import time
from collections.abc import Callable


def measure(func: Callable[[], object], *, repeat: int = 30, warmup: int = 3) -> list[float]:
    """func を warmup 回だけ空回ししてから、repeat 回測る。1回ごとの秒数のリストを返す。"""
    for _ in range(warmup):
        func()
    samples = []
    for _ in range(repeat):
        start = time.perf_counter()
        func()
        samples.append(time.perf_counter() - start)
    return samples


def percentile(samples: list[float], p: float) -> float:
    """p パーセント点（0〜100）。小さい順に並べ、間は直線でつなぐ（線形補間）。"""
    if not samples:
        raise ValueError("samples が空です")
    xs = sorted(samples)
    pos = (len(xs) - 1) * p / 100
    lo, hi = math.floor(pos), math.ceil(pos)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def summarize(samples: list[float]) -> dict[str, float]:
    return {
        "n": len(samples),
        "min": min(samples),
        "median": percentile(samples, 50),
        "mean": statistics.fmean(samples),
        "p95": percentile(samples, 95),
        "p99": percentile(samples, 99),
        "stdev": statistics.stdev(samples) if len(samples) > 1 else 0.0,
    }


if __name__ == "__main__":
    data = list(range(100_000, 0, -1))
    s = summarize(measure(lambda: sorted(data), repeat=50))
    for key, value in s.items():
        print(f"{key:>6}: {value if key == 'n' else f'{value * 1000:.3f} ms'}")
