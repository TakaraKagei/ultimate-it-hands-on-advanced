"""雑音を当てるネットを学習させ、できた点を測る（A01-AIML-012-H2 の模範解答）。"""

import numpy as np

from diffusion import add_noise

NONE = 2


def train(net, points, labels, sch, steps, rng, batch=256, lr=1e-3, p_uncond=0.1):
    """ランダムに選んだ点に、ランダムな時刻の雑音を足し、その雑音を当てるように学習する。

    p_uncond の割合で、ラベルを NONE（指定なし）にする。損失のリストを返す。
    """
    losses = []
    for _ in range(steps):
        idx = rng.integers(0, len(points), batch)
        x0, lab = points[idx], labels[idx].copy()
        lab[rng.random(batch) < p_uncond] = NONE
        t = rng.integers(0, sch["T"], batch)
        eps = rng.normal(size=x0.shape)
        losses.append(net.train_step(add_noise(x0, t, eps, sch), t, lab, eps, lr))
    return losses


def guided(net, label, w):
    """ラベルを指定した予測と、指定なしの予測を混ぜる関数 predict(x, t) を返す。

    eps ＝ (1 ＋ w) × eps(ラベル) − w × eps(指定なし)。w ＝ 0 なら、ラベルを指定しただけ。
    """
    def predict(x, t):
        tt = np.full(len(x), t)
        cond = net.predict(x, tt, np.full(len(x), label))
        if w == 0:
            return cond
        uncond = net.predict(x, tt, np.full(len(x), NONE))
        return (1 + w) * cond - w * uncond
    return predict


def nearest(a, b):
    """a の各点から、b のいちばん近い点までの距離（(len(a),)）。"""
    d = ((a[:, None, :] - b[None, :, :]) ** 2).sum(-1)
    return np.sqrt(d.min(1))


def quality(generated, reference):
    """precision：作った点から本物の形までの平均距離（小さいほど形の上にある）。
    coverage：本物の形から作った点までの平均距離（小さいほど形の全体を覆っている）。"""
    return {"precision": float(nearest(generated, reference).mean()),
            "coverage": float(nearest(reference, generated).mean())}
