"""A01-PROG-001-H1 のチェック内容。"""

import signal
import sys
import time
from collections import Counter

from helpers import load


def spin(sec):
    end = time.process_time() + sec
    while time.process_time() < end:
        pass


def heavy():
    spin(0.3)


def light():
    spin(0.1)


def job():
    heavy()
    light()
    return 7


def boom():
    spin(0.02)
    raise RuntimeError("わざと")


def test_1_名前と積み重ね():
    S = load("sampler")

    class Shop:
        def where(self):
            return sys._getframe()

    f = Shop().where()
    assert S.frame_name(f) == "test_1_名前と積み重ね.<locals>.Shop.where", "co_qualname を使う"
    me = sys._getframe()

    def inner():
        return S.stack_of(sys._getframe(), me)

    def outer():
        return inner()

    assert outer() == ("test_1_名前と積み重ね.<locals>.outer", "test_1_名前と積み重ね.<locals>.inner")


def test_2_サンプルを取る():
    S = load("sampler")
    old = signal.getsignal(signal.SIGPROF)
    result, c = S.sample(job, interval=0.002)
    assert result == 7
    assert isinstance(c, Counter) and sum(c.values()) >= 50
    assert all(st[0] == "job" for st in c), "積み重ねは fn から始める（sample の中は入れない）"
    h = sum(n for st, n in c.items() if "heavy" in st)
    li = sum(n for st, n in c.items() if "light" in st)
    assert 0.6 <= h / (h + li) <= 0.9, f"heavy は約75%のはず（{h}:{li}）"
    assert ("job", "heavy", "spin") in c
    assert signal.getitimer(signal.ITIMER_PROF) == (0.0, 0.0), "タイマーを止める"
    assert signal.getsignal(signal.SIGPROF) == old, "ハンドラを元に戻す"


def test_3_失敗しても後片づけ():
    S = load("sampler")
    old = signal.getsignal(signal.SIGPROF)
    try:
        S.sample(boom, interval=0.002)
    except RuntimeError:
        pass
    else:
        raise AssertionError("fn の例外はそのまま投げる")
    assert signal.getitimer(signal.ITIMER_PROF) == (0.0, 0.0) and signal.getsignal(signal.SIGPROF) == old


def test_4_たたむ_数える():
    S = load("sampler")
    c = Counter({("main", "b"): 2, ("main", "a", "x"): 3, ("main",): 1, ("f", "g", "f"): 4})
    assert S.fold(c) == "f;g;f 4\nmain 1\nmain;a;x 3\nmain;b 2"
    st = S.self_total(c)
    assert st["main"] == (1, 6) and st["x"] == (3, 3) and st["a"] == (0, 3)
    assert st["f"] == (4, 4), "再帰しても1回のサンプルで1つ"
    t = S.top(c, 2)
    assert [r[0] for r in t] == ["f", "x"] and abs(t[0][1] - 0.4) < 1e-9 and abs(t[0][2] - 0.4) < 1e-9
