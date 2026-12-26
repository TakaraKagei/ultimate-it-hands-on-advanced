"""A01-DATA-004-H2 模範解答：A/B テストのよくある誤りを、試して確かめる。"""

import random

from abtest import counts, two_prop_test


def peeking_false_positive(n_sims=2000, days=14, per_day=1000, p=0.10, alpha=0.05, seed=0):
    """A と B が同じ（本当の差がない）実験を n_sims 回。
    {"end": 最後の日にだけ検定して p < alpha だった割合, "peek": 毎日検定して、1 度でも p < alpha だった割合}"""
    rng = random.Random(seed)
    end = peek = 0
    for _ in range(n_sims):
        xa = na = xb = nb = 0
        hit = False
        for _ in range(days):
            for _ in range(per_day):
                if rng.random() < 0.5:
                    na += 1
                    xa += rng.random() < p
                else:
                    nb += 1
                    xb += rng.random() < p
            if two_prop_test(xa, na, xb, nb)["p"] < alpha:
                hit = True
        peek += hit
        end += two_prop_test(xa, na, xb, nb)["p"] < alpha
    return {"end": end / n_sims, "peek": peek / n_sims}


def segment_tests(rows, keys=("device", "user_type", "region")):
    """keys の値の組ごとの検定 [(組, diff, p)]（組の順）。"""
    groups = sorted({tuple(r[k] for k in keys) for r in rows})
    out = []
    for g in groups:
        c = counts(rows, lambda r, g=g: tuple(r[k] for k in keys) == g)
        t = two_prop_test(*c["A"], *c["B"])
        out.append((g, t["diff"], t["p"]))
    return out


def holm(pvalues, alpha=0.05):
    """Holm の方法で、有意と言えるもの（True/False のリスト、元の順）。"""
    order = sorted(range(len(pvalues)), key=lambda i: pvalues[i])
    ok = [False] * len(pvalues)
    m = len(pvalues)
    for k, i in enumerate(order):
        if pvalues[i] <= alpha / (m - k):
            ok[i] = True
        else:
            break
    return ok


def daily_lift(rows):
    """日ごとの (day, B の割合 − A の割合)。"""
    out = []
    for d in sorted({r["day"] for r in rows}):
        c = counts(rows, lambda r, d=d: r["day"] == d)
        out.append((d, c["B"][0] / c["B"][1] - c["A"][0] / c["A"][1]))
    return out


def lift_after(rows, first_day):
    """first_day 以降だけで検定した結果。"""
    c = counts(rows, lambda r: r["day"] >= first_day)
    return two_prop_test(*c["A"], *c["B"])
