"""A01-DATA-004-H1 模範解答：A/B テストの検定を、標準ライブラリで作る。"""

import csv
import math
import random
from statistics import NormalDist

N = NormalDist()


def load(path):
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in ("session_id", "day", "converted", "revenue"):
            r[k] = int(r[k])
    return rows


def counts(rows, where=lambda r: True):
    """{"A": (注文した数, 人数), "B": (…)}"""
    out = {"A": [0, 0], "B": [0, 0]}
    for r in rows:
        if where(r):
            out[r["variant"]][0] += r["converted"]
            out[r["variant"]][1] += 1
    return {k: tuple(v) for k, v in out.items()}


def two_prop_test(x_a, n_a, x_b, n_b):
    """2 つの割合の z 検定（両側）。{"diff"（B − A）, "z", "p", "ci"（差の 95% 信頼区間）}。
    z は 2 つを合わせた割合で、信頼区間はそれぞれの割合で計算する。"""
    pa, pb = x_a / n_a, x_b / n_b
    pool = (x_a + x_b) / (n_a + n_b)
    se0 = math.sqrt(pool * (1 - pool) * (1 / n_a + 1 / n_b))
    z = (pb - pa) / se0
    p = 2 * (1 - N.cdf(abs(z)))
    se = math.sqrt(pa * (1 - pa) / n_a + pb * (1 - pb) / n_b)
    return {"diff": pb - pa, "z": z, "p": p, "ci": (pb - pa - 1.96 * se, pb - pa + 1.96 * se)}


def srm_p(n_a, n_b, ratio_a=0.5):
    """割り当ての比が決めたとおりか（カイ二乗検定、自由度 1）の p 値。"""
    n = n_a + n_b
    ea, eb = n * ratio_a, n * (1 - ratio_a)
    chi2 = (n_a - ea) ** 2 / ea + (n_b - eb) ** 2 / eb
    return math.erfc(math.sqrt(chi2 / 2))


def sample_size(p0, mde, alpha=0.05, power=0.8):
    """1 つの組に要る人数（両側）。p0 は今の割合、mde は見つけたい差（ポイント、例：0.008）。切り上げ。"""
    p1 = p0 + mde
    za, zb = N.inv_cdf(1 - alpha / 2), N.inv_cdf(power)
    pbar = (p0 + p1) / 2
    n = (za * math.sqrt(2 * pbar * (1 - pbar)) + zb * math.sqrt(p0 * (1 - p0) + p1 * (1 - p1))) ** 2 / mde ** 2
    return math.ceil(n)


def bootstrap_diff_ci(a, b, n_boot=2000, seed=0, stat=lambda xs: sum(xs) / len(xs)):
    """b の stat − a の stat の、ブートストラップの 95% 区間 (下, 上)（2.5% と 97.5% の順位の値）。"""
    rng = random.Random(seed)
    diffs = []
    for _ in range(n_boot):
        sa = [a[rng.randrange(len(a))] for _ in a]
        sb = [b[rng.randrange(len(b))] for _ in b]
        diffs.append(stat(sb) - stat(sa))
    diffs.sort()
    return diffs[int(0.025 * n_boot)], diffs[int(0.975 * n_boot) - 1]
