"""自動微分（Value）と、NumPy で手書きした逆伝播の速さを比べる。教材の図のための実験。

    .venv/bin/python 2-materials/answers/advanced/aiml/A01-AIML-004/experiment/exp_speed.py
"""

import gc
import json
import platform
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(ROOT / "2-materials/answers/advanced/aiml/A01-AIML-003"))

import autodiff  # noqa: E402
import mlp  # noqa: E402
import nn_auto  # noqa: E402

NOOP = autodiff.Value(0)._backward


def auto_free(params, X, y):
    """backward のあと、使い終わった _backward を捨てて、循環参照を切る版。"""
    P = nn_auto.to_values(params)
    loss = nn_auto.loss_value(P, X, y)
    loss.grad = 1.0
    for v in reversed(loss.topo_order()):
        v._backward()
        v._backward = NOOP


def timed(fn, repeat):
    out = []
    for _ in range(repeat):
        t = time.perf_counter()
        fn()
        out.append(time.perf_counter() - t)
    return statistics.median(out)


def gc_stats(fn) -> dict:
    """fn を1回動かす間に、ガベージコレクション（GC）が何回動き、合わせて何秒かかったかを数える。"""
    events, start = [], {}

    def cb(phase, info):
        if phase == "start":
            start["t"] = time.perf_counter()
        else:
            events.append((info["generation"], time.perf_counter() - start["t"]))

    gc.collect()
    gc.callbacks.append(cb)
    try:
        t = time.perf_counter()
        fn()
        total = time.perf_counter() - t
    finally:
        gc.callbacks.remove(cb)
    return {"total_s": total, "collections": len(events), "gc_s": sum(e[1] for e in events),
            "by_generation": [sum(1 for g, _ in events if g == k) for k in range(3)]}


def main() -> None:
    X, y = mlp.load(ROOT / "1-workspace/14-aiml/03-neural-net/data/customers.csv")
    params = mlp.init(2, 8, seed=0)
    rows = []
    for n in [25, 50, 100, 200, 400]:
        Xn, yn = X[:n], y[:n]

        def numpy_step():
            p, cache = mlp.forward(params, Xn)
            mlp.backward(params, cache, yn)

        def auto_step():
            nn_auto.auto_grads(params, Xn, yn)

        P = nn_auto.to_values(params)
        nodes = len(nn_auto.loss_value(P, Xn, yn).topo_order())
        row = {"n": n, "numpy_s": timed(numpy_step, 200), "auto_s": timed(auto_step, 15), "nodes": nodes}
        gc.disable()
        try:
            row["auto_nogc_s"] = timed(auto_step, 15)
        finally:
            gc.enable()
        row["gc"] = gc_stats(auto_step)
        rows.append(row)
        print(rows[-1])
    # 学習のように、同じ計算を15回くり返したときの1回ずつの時間（N=400）
    repeat = {}
    for name, fn in [("normal", nn_auto.auto_grads), ("free", auto_free)]:
        gens = [0, 0, 0]
        gc_time = [0.0]
        start = {}

        def cb(phase, info):
            if phase == "start":
                start["t"] = time.perf_counter()
            else:
                gens[info["generation"]] += 1
                gc_time[0] += time.perf_counter() - start["t"]

        gc.collect()
        gc.callbacks.append(cb)
        times = []
        try:
            for _ in range(15):
                t = time.perf_counter()
                fn(params, X, y)
                times.append(time.perf_counter() - t)
        finally:
            gc.callbacks.remove(cb)
        repeat[name] = {"times": times, "by_generation": gens, "gc_s": gc_time[0], "sum_s": sum(times)}
        print(name, round(statistics.median(times), 4), gens, round(gc_time[0], 3), round(sum(times), 3))
    info = {"python": platform.python_version(), "machine": platform.machine(), "rows": rows, "repeat400": repeat}
    (HERE / "speed.json").write_text(json.dumps(info, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
