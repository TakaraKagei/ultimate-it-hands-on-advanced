"""雑音を足す・雑音を取る（A01-AIML-012-H1 の模範解答）。"""

import numpy as np


def schedule(T=200, beta_start=1e-4, beta_end=0.05):
    """各時刻に足す雑音の大きさ beta と、alpha ＝ 1 − beta、alpha_bar（alpha の累積の積）を返す。"""
    betas = np.linspace(beta_start, beta_end, T)
    alphas = 1 - betas
    return {"T": T, "betas": betas, "alphas": alphas, "alpha_bar": np.cumprod(alphas)}


def add_noise(x0, t, eps, sch):
    """x0 に、時刻 t（0〜T−1、点ごとに違ってよい）までの雑音を一度に足した x_t を返す。

    x_t ＝ √alpha_bar[t] × x0 ＋ √(1 − alpha_bar[t]) × eps
    """
    ab = sch["alpha_bar"][np.asarray(t)][..., None]
    return np.sqrt(ab) * x0 + np.sqrt(1 - ab) * eps


def step(xt, t, eps_pred, sch, rng):
    """時刻 t の x_t から、当てた雑音 eps_pred を使って、時刻 t−1 の点を作る（t は全部の点で同じ整数）。"""
    a, ab, b = sch["alphas"][t], sch["alpha_bar"][t], sch["betas"][t]
    mean = (xt - b / np.sqrt(1 - ab) * eps_pred) / np.sqrt(a)
    if t == 0:
        return mean
    return mean + np.sqrt(b) * rng.normal(size=xt.shape)


def sample(predict, n, sch, rng, keep=()):
    """雑音から始めて、T−1, …, 0 の順に step をくり返し、n 個の点を作る。

    predict(x, t) は、時刻 t（整数）の点 x に混ざった雑音を当てる関数。
    keep に入れた時刻の途中の点も、{時刻: 点} の辞書で一緒に返す。
    """
    x = rng.normal(size=(n, 2))
    snaps = {}
    for t in reversed(range(sch["T"])):
        if t in keep:
            snaps[t] = x.copy()
        x = step(x, t, predict(x, t), sch, rng)
    return x, snaps
