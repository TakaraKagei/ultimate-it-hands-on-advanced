"""小さなプロパティベーステスト（A01-PROG-007-H1 の模範解答）。"""

import random
from dataclasses import dataclass


class Gen:
    def __init__(self, draw, shrink):
        self.draw, self.shrink = draw, shrink


def integers(lo, hi):
    if lo > hi:
        raise ValueError("lo <= hi")
    target = lo if lo > 0 else hi if hi < 0 else 0

    def shrink(v):
        if v == target:
            return
        yield target
        d = (v - target) // 2 if v > target else -((target - v) // 2)
        while d != 0:
            yield v - d
            d = d // 2 if d > 0 else -((-d) // 2)
        step = 1 if v > target else -1
        if v - step != target:
            yield v - step

    return Gen(lambda rng: rng.randint(lo, hi), shrink)


def sampled_from(seq):
    seq = list(seq)
    if not seq:
        raise ValueError("空")

    def shrink(v):
        i = seq.index(v)
        yield from seq[:i]

    return Gen(lambda rng: rng.choice(seq), shrink)


def lists(elem, max_len=10):
    def draw(rng):
        return [elem.draw(rng) for _ in range(rng.randint(0, max_len))]

    def shrink(xs):
        n = len(xs)
        if n == 0:
            return
        yield []
        if n > 1:
            yield xs[: n // 2]
            yield xs[n // 2:]
        for i in range(n):
            yield xs[:i] + xs[i + 1:]
        for i, x in enumerate(xs):
            for y in elem.shrink(x):
                yield xs[:i] + [y] + xs[i + 1:]

    return Gen(draw, shrink)


@dataclass
class Failure:
    args: tuple
    error: str
    tries: int
    shrinks: int


def _fails(prop, args):
    try:
        ok = prop(*args)
    except Exception as e:  # noqa: BLE001 何で失敗しても「失敗」
        return f"{type(e).__name__}: {e}"
    return None if ok is not False else "False を返した"


def check(prop, *gens, runs=200, seed=0, max_shrinks=2000):
    """性質 prop を runs 回ためす。成り立てば None。崩れたら、小さくした例の Failure。"""
    rng = random.Random(seed)
    for tries in range(1, runs + 1):
        args = tuple(g.draw(rng) for g in gens)
        err = _fails(prop, args)
        if err is None:
            continue
        shrinks = 0
        improved = True
        while improved and shrinks < max_shrinks:
            improved = False
            for i, g in enumerate(gens):
                for cand in g.shrink(args[i]):
                    new = args[:i] + (cand,) + args[i + 1:]
                    e2 = _fails(prop, new)
                    if e2 is not None:
                        args, err, shrinks, improved = new, e2, shrinks + 1, True
                        break
                if improved:
                    break
        return Failure(args, err, tries, shrinks)
    return None
