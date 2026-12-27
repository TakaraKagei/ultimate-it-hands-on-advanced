"""A01-CAP-003-H1 のチェック内容。"""

import importlib.util
import threading
import time

from helpers import TARGET


def _lg():
    spec = importlib.util.spec_from_file_location("loadgen", TARGET / "perf" / "loadgen.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_1_パーセンタイル():
    m = _lg()
    v = list(range(1, 101))
    assert m.percentile(v, 50) == 50 and m.percentile(v, 99) == 99 and m.percentile(v, 100) == 100
    assert m.percentile([7], 99) == 7 and m.percentile([], 50) is None
    assert m.percentile([3, 1, 2], 50) == 2, "並べかえてから選ぶ"
    assert m.percentile(list(range(1, 11)), 99) == 10, "最も近い順位の方法：ceil(0.99 × 10) = 10 番目"


def test_2_まとめ():
    m = _lg()
    s = m.summarize([(200, 0.010), (200, 0.020), (429, 0.030), (200, 1.0)])
    assert s["count"] == 4 and s["codes"] == {200: 3, 429: 1}
    assert abs(s["p50_ms"] - 20) < 1e-6 and abs(s["p99_ms"] - 1000) < 1e-6 and abs(s["max_ms"] - 1000) < 1e-6


def test_3_返事を待たずに出す():
    m = _lg()
    t0 = time.perf_counter()
    res = m.open_loop(lambda i: (time.sleep(0.2), 200)[1], 50, 1.0)
    took = time.perf_counter() - t0
    assert len(res) == 50, "1 秒 50 件 × 1 秒 ＝ 50 件"
    assert took < 2.0, f"返事を待ってから次を出している（{took:.1f} 秒かかった）"
    assert m.summarize(res)["p50_ms"] < 500


def test_4_遅さは出すはずだった時刻から():
    m = _lg()

    def send(i):
        time.sleep(0.5 if i == 5 else 0.001)
        return 200
    res = m.open_loop(send, 100, 1.0, workers=1)
    s = m.summarize(res)
    assert s["count"] == 100
    assert s["p99_ms"] >= 300, ("止まっている間に出すはずだった頼みも、遅れとして数える"
                                f"（p99 が {s['p99_ms']:.0f} ミリ秒。実際に出した時刻から測っていないか）")


def test_5_返事を待つ測り方の見落とし():
    m = _lg()
    t0 = time.perf_counter()
    stalled = threading.Event()

    def send(i):
        if time.perf_counter() - t0 > 0.3 and not stalled.is_set():
            stalled.set()
            time.sleep(0.5)
        else:
            time.sleep(0.005)
        return 200
    s = m.summarize(m.closed_loop(send, 2, 1.2))
    assert s["max_ms"] >= 450, "止まった 1 件は、最大に出る"
    assert s["p99_ms"] < 100, "返事を待つ測り方では、止まっている間の頼みが出ないので、p99 は小さく見える"
    assert s["codes"] == {200: s["count"]}
