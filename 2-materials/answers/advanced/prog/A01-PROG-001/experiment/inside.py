"""コンテナの中で、プロファイラの見え方と、直したときの速さを測る（exp_profile.py が呼ぶ）。"""

import cProfile
import csv
import io
import json
import pstats
import shutil
import statistics
import sys
import time
from functools import lru_cache
from pathlib import Path

SRC = Path("/repo/1-workspace/04-prog/01-profile")
ANS = Path("/repo/2-materials/answers/advanced/prog/A01-PROG-001")
W = Path("/tmp/prof")


def best(fn, n=5):
    ts = []
    for _ in range(n):
        t = time.perf_counter()
        fn()
        ts.append(time.perf_counter() - t)
    return min(ts), statistics.median(ts)


def main():
    shutil.copytree(SRC, W)
    for f in ("sampler.py", "flame.py"):
        shutil.copy(ANS / f, W / f)
    shutil.copy(ANS / "experiment/report_fast.py", W / "tools/report_fast.py")
    sys.path[:0] = [str(W), str(W / "tools")]
    import make_orders
    t0 = time.perf_counter()
    make_orders.main(200000)
    gen_s = time.perf_counter() - t0
    import flame
    import report
    import report_fast
    import sampler
    items = report.load_items()
    with (report.OUT / "orders.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    res = {"rows": len(rows), "gen_s": round(gen_s, 3)}
    base = report.build(rows, items)
    res["plain"] = best(lambda: report.build(rows, items))

    # cProfile
    pr = cProfile.Profile()
    t = time.perf_counter()
    pr.enable()
    report.build(rows, items)
    pr.disable()
    res["cprofile_s"] = time.perf_counter() - t
    st = pstats.Stats(pr, stream=io.StringIO())
    tot = sum(v[2] for v in st.stats.values())
    share = {}
    for (fname, line, func), v in st.stats.items():
        share[func] = share.get(func, 0) + v[2]
    res["cprofile_top"] = sorted(((k, round(v / tot, 3)) for k, v in share.items()), key=lambda kv: -kv[1])[:8]
    res["cprofile_calls"] = sum(v[1] for v in st.stats.values())

    # 自作のサンプリング
    runs = []
    for interval in (0.001, 0.001, 0.001, 0.01):
        t = time.perf_counter()
        _, c = sampler.sample(report.build, rows, items, interval=interval)
        runs.append({"interval": interval, "s": time.perf_counter() - t, "samples": sum(c.values()),
                     "top": [(k, round(s, 3), round(tt, 3)) for k, s, tt in sampler.top(c, 6)]})
    res["sampler"] = runs
    (W / "out/report.folded").write_text(sampler.fold(c))
    _, c = sampler.sample(report.build, rows, items, interval=0.001)
    res["folded_1ms"] = sampler.fold(c)
    res["flame_rects"] = len(flame.layout(c))

    # 山田さんの版（lru_cache）
    m0, p0 = report.money, report.parse_day
    report.money = lru_cache(maxsize=None)(m0)
    report.parse_day = lru_cache(maxsize=None)(p0)
    assert report.build(rows, items) == base
    res["yamada_warm"] = best(lambda: report.build(rows, items))

    def cold():
        report.money.cache_clear()
        report.parse_day.cache_clear()
        report.build(rows, items)

    res["yamada_cold"] = best(cold)
    res["yamada_cache"] = {"money": report.money.cache_info()._asdict(),
                           "parse_day": report.parse_day.cache_info()._asdict()}
    report.money, report.parse_day = m0, p0
    t = time.perf_counter()
    make_orders.main(200000)
    report.main()
    res["yamada_before_measure_s"] = time.perf_counter() - t

    # 測って直した版
    assert report_fast.build_fast(rows, items, report.money) == base
    res["fast"] = best(lambda: report_fast.build_fast(rows, items, report.money))
    _, c = sampler.sample(report_fast.build_fast, rows, items, report.money, interval=0.001)
    res["fast_top"] = [(k, round(s, 3), round(tt, 3)) for k, s, tt in sampler.top(c, 6)]
    print("JSON:" + json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
