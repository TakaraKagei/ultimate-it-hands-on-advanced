"""A01-START-003-H1 のチェック内容。"""

import math

from helpers import load


def close(a, b):
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12)


def test_1_空回しのあとに決まった回数だけ測る():
    m = load("bench")
    calls = []
    samples = m.measure(lambda: calls.append(1), repeat=7, warmup=2)
    assert len(calls) == 9, f"warmup=2・repeat=7 なら、関数は9回呼ばれるはずですが、{len(calls)}回でした"
    assert len(samples) == 7, f"返すリストは repeat 回分（7個）のはずですが、{len(samples)}個でした"
    assert all(isinstance(x, float) and x >= 0 for x in samples), "1回ごとの秒数（0以上の float）を返そう"


def test_2_遅い関数は長く測れる():
    m = load("bench")
    fast = m.measure(lambda: None, repeat=5, warmup=0)
    slow = m.measure(lambda: sum(range(200_000)), repeat=5, warmup=0)
    assert min(slow) > max(fast), "重い処理のほうが、時間が長く測れるはずです。time.perf_counter() で測っているか確かめよう"


def test_3_パーセント点は線形補間():
    m = load("bench")
    xs = [5.0, 1.0, 4.0, 2.0, 3.0]
    assert close(m.percentile(xs, 50), 3.0), f"[1,2,3,4,5] の50パーセント点は 3.0 のはず（{m.percentile(xs, 50)}）"
    assert close(m.percentile(xs, 0), 1.0) and close(m.percentile(xs, 100), 5.0), "0と100パーセント点は、最小と最大のはずです"
    assert close(m.percentile(xs, 90), 4.6), f"90パーセント点は 4.6（4と5の間を0.6の位置）のはずですが、{m.percentile(xs, 90)}でした"
    assert close(m.percentile([10.0, 20.0], 25), 12.5), "2つの値の25パーセント点は、間を直線でつないだ 12.5 のはずです"
    assert xs == [5.0, 1.0, 4.0, 2.0, 3.0], "percentile は、渡されたリストを並べ替えてしまわないようにしよう"


def test_4_まとめの値():
    m = load("bench")
    xs = [0.010, 0.011, 0.012, 0.010, 0.050]
    s = m.summarize(xs)
    for key in ["n", "min", "median", "mean", "p95", "p99", "stdev"]:
        assert key in s, f"summarize の結果に {key!r} がありません"
    assert s["n"] == 5
    assert close(s["min"], 0.010) and close(s["median"], 0.011), "最小と中央値が違います"
    assert close(s["mean"], 0.0186), f"平均は 0.0186 のはずですが、{s['mean']}でした"
    assert close(s["p95"], 0.0424), f"p95 は 0.0424 のはずですが、{s['p95']}でした"
    assert s["mean"] > s["median"], "外れた値（0.050）があると、平均は中央値より大きくなるはずです"
