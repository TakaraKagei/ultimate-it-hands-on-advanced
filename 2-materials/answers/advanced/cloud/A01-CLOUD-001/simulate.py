"""A01-CLOUD-001-H2 の模範解答：落ちる予定から、可用性を時間で数える。計算と実験を結ぶ。"""

import random


def schedule(seed, T, up_mean, down):
    """[(落ちる時刻, 戻す時刻)]。random.Random(seed) で、落ちるまでの時間は平均 up_mean の指数分布（expovariate）、
    落ちている長さは down（T で切る）。数は小数 2 けたに丸める。chaos_lab.py の schedule と同じ。"""
    rnd, t, out = random.Random(seed), 0.0, []
    while True:
        t += rnd.expovariate(1 / up_mean)
        if t >= T:
            return out
        out.append((round(t, 2), round(min(t + down, T), 2)))
        t += down


def merge(intervals):
    """重なる区間をまとめる（始まりの順）。"""
    out = []
    for s, e in sorted(intervals):
        if out and s <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out


def intersect(a, b):
    """2つの区間のリスト（それぞれ merge 済み）の、両方が落ちている区間。"""
    out, i, j = [], 0, 0
    while i < len(a) and j < len(b):
        s, e = max(a[i][0], b[j][0]), min(a[i][1], b[j][1])
        if s < e:
            out.append((s, e))
        if a[i][1] < b[j][1]:
            i += 1
        else:
            j += 1
    return out


def length(intervals):
    return sum(e - s for s, e in merge(intervals))


def predict(plans, T, mode):
    """予定から、成功する割合の予想。mode：
    "one"…1台（plans[0]）・"pick"…順番に振り分け、やり直さない（台ごとの可用性の平均）・
    "any"…落ちた台を避けてやり直す（全部の台が同時に落ちている時間だけ失敗）。小数 4 けた。"""
    avail = [1 - length(p) / T for p in plans]
    if mode == "one":
        r = avail[0]
    elif mode == "pick":
        r = sum(avail) / len(avail)
    elif mode == "any":
        both = merge(plans[0])
        for p in plans[1:]:
            both = intersect(both, merge(p))
        r = 1 - length(both) / T
    else:
        raise ValueError(mode)
    return round(r, 4)


def long_run(seed, up_mean, down, T=100000.0):
    """長く回したときの可用性。up_mean / (up_mean + down) に近づくことを確かめる。小数 4 けた。"""
    return round(1 - length(schedule(seed, T, up_mean, down)) / T, 4)
