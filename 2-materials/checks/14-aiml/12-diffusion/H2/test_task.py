"""A01-AIML-012-H2 のチェック内容。"""

import numpy as np

from helpers import TARGET, load


class Recorder:
    """train が渡したものを覚えておく、にせのネット。"""

    def __init__(self):
        self.calls = []

    def train_step(self, x, t, labels, target, lr):
        self.calls.append((x.copy(), t.copy(), labels.copy(), target.copy()))
        return 1.0 / (len(self.calls))

    def predict(self, x, t, labels):
        return np.stack([labels.astype(float), np.full(len(x), 1.0)], 1)


def test_1_学習の1回分():
    m = load("train")
    d = load("diffusion")
    s = d.schedule()
    net = Recorder()
    pts = np.array([[0.5, 0.5], [-0.5, -0.5]])
    losses = m.train(net, pts, np.array([0, 1]), s, 200, np.random.default_rng(0), batch=100)
    assert len(losses) == 200 and losses[0] == 1.0, "損失を、1回ごとにリストに入れて返そう"
    labels = np.concatenate([c[2] for c in net.calls])
    assert 0.07 < np.mean(labels == 2) < 0.13, "p_uncond（0.1）の割合で、ラベルを 2（指定なし）にしよう"
    ts = np.concatenate([c[1] for c in net.calls])
    assert ts.min() == 0 and ts.max() == 199, "時刻は 0〜T−1 から、点ごとにランダムに選ぼう"
    x, t, lab, eps = net.calls[0]
    x0 = (x - np.sqrt(1 - s["alpha_bar"][t])[:, None] * eps) / np.sqrt(s["alpha_bar"][t])[:, None]
    assert np.allclose(np.abs(x0), 0.5), "add_noise で雑音を足した点を渡し、当てる答え（target）は足した雑音そのもの"


def test_2_ガイダンス():
    m = load("train")
    net = Recorder()
    x = np.zeros((3, 2))
    assert np.allclose(m.guided(net, 1, 0)(x, 10)[:, 0], 1.0), "w ＝ 0 なら、ラベルを指定した予測そのもの"
    got = m.guided(net, 1, 3)(x, 10)
    assert np.allclose(got[:, 0], (1 + 3) * 1 - 3 * 2), "(1 ＋ w) × eps(ラベル) − w × eps(指定なし)。指定なしはラベル 2"


def test_3_近さを測る():
    m = load("train")
    a = np.array([[0.0, 0.0], [3.0, 4.0]])
    b = np.array([[0.0, 1.0]])
    assert np.allclose(m.nearest(a, b), [1.0, np.sqrt(9 + 9)])
    q = m.quality(np.array([[0.0, 0.0]]), np.array([[0.0, 0.0], [0.0, 2.0]]))
    assert np.isclose(q["precision"], 0.0) and np.isclose(q["coverage"], 1.0), \
        "precision は作った点 → 本物、coverage は本物 → 作った点の平均距離"


def test_4_本物のネットで学習():
    m = load("train")
    d = load("diffusion")
    import sys
    sys.path.insert(0, str(TARGET))
    import net as N
    import shapes
    s = d.schedule()
    rng = np.random.default_rng(0)
    pts, lab = shapes.dataset(2000, rng)
    net = N.Net(T=s["T"], hidden=64)
    losses = m.train(net, pts, lab, s, 3000, rng)
    assert np.mean(losses[-300:]) < np.mean(losses[:100]) and np.mean(losses[-300:]) < 0.25, \
        f"損失が下がっていません：{np.mean(losses[:100]):.3f} → {np.mean(losses[-300:]):.3f}"
    g, _ = d.sample(m.guided(net, 0, 1), 300, s, np.random.default_rng(1))
    q = m.quality(g, shapes.cup(2000, np.random.default_rng(9), noise=0))
    assert q["precision"] < 0.2, f"作った点が、カップの形から離れすぎています：{q['precision']:.3f}"
