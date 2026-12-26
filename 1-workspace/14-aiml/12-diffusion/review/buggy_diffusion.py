"""後輩の山田さんが書いた、雑音を足す・取る処理（A01-AIML-012-R1 で調べる対象）。

「学習の損失が、教材の値（約0.19）よりずっと大きい0.67くらいで止まる。
それに、作った点が細い線に集まりすぎて、形の一部しか出てこない」とのこと。
"""

import numpy as np


def schedule(T=200, beta_start=1e-4, beta_end=0.05):
    betas = np.linspace(beta_start, beta_end, T)
    alphas = 1 - betas
    return {"T": T, "betas": betas, "alphas": alphas, "alpha_bar": np.cumprod(alphas)}


def add_noise(x0, t, eps, sch):
    a = sch["alphas"][np.asarray(t)][..., None]
    return np.sqrt(a) * x0 + np.sqrt(1 - a) * eps


def step(xt, t, eps_pred, sch, rng):
    a, ab, b = sch["alphas"][t], sch["alpha_bar"][t], sch["betas"][t]
    mean = (xt - b / np.sqrt(1 - ab) * eps_pred) / np.sqrt(a)
    return mean


def sample(predict, n, sch, rng, keep=()):
    x = rng.normal(size=(n, 2))
    snaps = {}
    for t in reversed(range(sch["T"])):
        if t in keep:
            snaps[t] = x.copy()
        x = step(x, t, predict(x, t), sch, rng)
    return x, snaps
