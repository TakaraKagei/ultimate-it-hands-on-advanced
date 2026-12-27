"""A01-ARCH-001-H2 模範解答：可用性と遅さの目標を、数字で確かめる。"""

import random

from estimate import percentile


def downtime_minutes(availability, days=30):
    """目標の可用性で、days 日のうちに止まってよい分数（エラーバジェット）。"""
    return (1 - availability) * days * 24 * 60


def serial(*avail):
    """全部が動いていないと使えない（直列）：かけ算。"""
    out = 1.0
    for a in avail:
        out *= a
    return out


def parallel(*avail):
    """どれか 1 つ動けば使える（並列）：1 −（全部が止まる確率）。"""
    down = 1.0
    for a in avail:
        down *= 1 - a
    return 1 - down


def p_any_slow(p, n):
    """1 回の呼び出しが遅い確率 p。n 個を同時に呼んで、どれか 1 つでも遅い確率。"""
    return 1 - (1 - p) ** n


def fanout_predict(single, n, trials=4000, seed=1):
    """単発の遅さの記録 single から、n 個を同時に呼んだときの遅さ（いちばん遅いもの）を作って測る。"""
    rnd = random.Random(seed)
    totals = [max(rnd.choice(single) for _ in range(n)) for _ in range(trials)]
    return {"p50": percentile(totals, 50), "p99": percentile(totals, 99)}


def budget_left(availability, days, bad_minutes):
    """止まった分数を引いて、エラーバジェットがどれだけ残っているか（割合。負なら使いすぎ）。"""
    b = downtime_minutes(availability, days)
    return (b - bad_minutes) / b
