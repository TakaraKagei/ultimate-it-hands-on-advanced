"""サンプリングのプロファイラ（A01-PROG-001-H1 の模範解答）。Linux・macOS のメインスレッドで動く。"""

import signal
import sys
from collections import Counter


def frame_name(frame):
    code = frame.f_code
    return getattr(code, "co_qualname", code.co_name)


def stack_of(frame, stop):
    """frame から呼び出し元へたどり、stop の frame の手前まで。根もと（外側）から順のタプル。"""
    names = []
    while frame is not None and frame is not stop:
        names.append(frame_name(frame))
        frame = frame.f_back
    return tuple(reversed(names))


def sample(fn, *args, interval=0.001, **kwargs):
    """fn(*args, **kwargs) を動かしながら、CPU の時間 interval 秒ごとに呼び出しの積み重ねを記録する。
    (fn の戻り値, Counter{積み重ねのタプル: 回数}) を返す。"""
    counts = Counter()
    me = sys._getframe()

    def on_tick(signum, frame):
        st = stack_of(frame, me)
        if st:
            counts[st] += 1

    old = signal.signal(signal.SIGPROF, on_tick)
    signal.setitimer(signal.ITIMER_PROF, interval, interval)
    try:
        result = fn(*args, **kwargs)
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0, 0)
        signal.signal(signal.SIGPROF, old)
    return result, counts


def fold(counts):
    """flamegraph.pl の形：「a;b;c 回数」の行。積み重ねの文字の順に並べる。"""
    return "\n".join(f"{';'.join(st)} {n}" for st, n in sorted(counts.items()))


def self_total(counts):
    """関数ごとの {名前: (自分の回数, 中も含めた回数)}。再帰していても、1回のサンプルで1つと数える。"""
    own, total = Counter(), Counter()
    for st, n in counts.items():
        own[st[-1]] += n
        for name in set(st):
            total[name] += n
    return {k: (own.get(k, 0), total[k]) for k in total}


def top(counts, n=10):
    """自分の回数の多い順に (名前, 自分の割合, 中も含めた割合)。"""
    all_ = sum(counts.values())
    rows = sorted(self_total(counts).items(), key=lambda kv: (-kv[1][0], -kv[1][1], kv[0]))
    return [(k, s / all_, t / all_) for k, (s, t) in rows[:n]]
