"""A01-PROG-002-H2 のチェック内容。"""

import json
import math
import random
import tracemalloc
import types
from collections import Counter

from helpers import load


def gen(n, seed=3):
    rng = random.Random(seed)
    for i in range(n):
        yield json.dumps({"t": i, "store": f"S{rng.randrange(20):02d}", "path": rng.choice(["/a", "/b", "/c"]),
                          "status": 200, "ms": int(rng.lognormvariate(4, 0.8)), "member": f"M{i}"}) + "\n"


def test_1_少しずつ読む():
    S = load("stream")

    def src():
        yield '{"store":"S01","path":"/a","ms":5}\n'
        yield '{"store":"S02","path":"/b","ms":"7"}\n'
        raise AssertionError("3行目まで読んではいけない")

    it = S.iter_rows(src())
    assert isinstance(it, types.GeneratorType)
    assert next(it) == ("S01", "/a", 5) and next(it) == ("S02", "/b", 7)


def test_2_読めない行():
    S = load("stream")
    bad = S.Bad()
    rows = list(S.iter_rows(["\n", "not json\n", '{"store":"S1"}\n', '{"store":"S1","path":"/a","ms":3}\n',
                             '{"store":"S1","path":"/a","ms":"x"}\n'], bad))
    assert rows == [("S1", "/a", 3)] and bad.count == 3, "空の行は数えずに飛ばす"


def test_3_ヒストグラム():
    S = load("stream")
    h = S.Hist()
    vals = [random.Random(1).randrange(0, 3000) for _ in range(1)] + list(range(1, 101))
    for v in vals:
        h.add(v)
    s = sorted(vals)
    for q in (0.5, 0.95, 1.0):
        assert h.quantile(q) == s[math.ceil(q * len(s)) - 1]
    h.add(99999)
    assert h.quantile(1.0) == 5000, "5000より大きい値は5000として数える"
    try:
        S.Hist().quantile(0.95)
    except ValueError:
        pass
    else:
        raise AssertionError("空なら ValueError")


def test_4_集計():
    S = load("stream")
    lines = list(gen(3000))
    res, paths = S.summarize(S.iter_rows(lines))
    rows = [json.loads(x) for x in lines]
    by = {}
    for r in rows:
        by.setdefault(r["store"], []).append(min(r["ms"], 5000))
    want = {k: (len(v), sorted(v)[math.ceil(0.95 * len(v)) - 1]) for k, v in sorted(by.items())}
    assert res == want and list(res) == sorted(res)
    assert paths == Counter(r["path"] for r in rows)


def test_5_メモリが増えない():
    S = load("stream")
    tracemalloc.start()
    res, _ = S.summarize(S.iter_rows(gen(200000)))
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert sum(n for n, _ in res.values()) == 200000
    assert peak < 3 * 2**20, f"20万行でも、使うメモリは小さいまま（peak {peak / 2**20:.1f} MiB）"
