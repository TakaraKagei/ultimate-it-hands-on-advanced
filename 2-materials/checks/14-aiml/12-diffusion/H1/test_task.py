"""A01-AIML-012-H1 のチェック内容。"""

import numpy as np

from helpers import load


def test_1_雑音の予定():
    m = load("diffusion")
    s = m.schedule()
    assert s["T"] == 200 and s["betas"].shape == (200,), "決まった値は T=200"
    assert np.isclose(s["betas"][0], 1e-4) and np.isclose(s["betas"][-1], 0.05)
    assert np.allclose(s["alphas"], 1 - s["betas"])
    assert np.allclose(s["alpha_bar"], np.cumprod(1 - s["betas"])), "alpha_bar は alpha の累積の積"


def test_2_雑音を足す():
    m = load("diffusion")
    s = m.schedule()
    x0 = np.array([[1.0, 2.0], [3.0, -1.0]])
    eps = np.array([[0.5, -0.5], [1.0, 0.0]])
    t = np.array([0, 150])
    ab = s["alpha_bar"][t][:, None]
    assert np.allclose(m.add_noise(x0, t, eps, s), np.sqrt(ab) * x0 + np.sqrt(1 - ab) * eps), \
        "x_t ＝ √alpha_bar[t] × x0 ＋ √(1 − alpha_bar[t]) × eps（点ごとに t が違ってよい）"
    rng = np.random.default_rng(0)
    big = m.add_noise(np.ones((20000, 2)), np.full(20000, 199), rng.normal(size=(20000, 2)), s)
    assert abs(big.mean() - np.sqrt(s["alpha_bar"][199])) < 0.03 and abs(big.std() - 1) < 0.03, \
        "最後の時刻では、ほとんど雑音（平均0.08くらい、ばらつき1くらい）になるはず"


def test_3_雑音を1歩取る():
    m = load("diffusion")
    s = m.schedule()
    x = np.array([[0.4, -0.3]])
    e = np.array([[0.1, 0.2]])
    a0, b0 = m.step(x, 0, e, s, np.random.default_rng(1)), m.step(x, 0, e, s, np.random.default_rng(2))
    assert np.allclose(a0, b0), "t ＝ 0 では、乱数の雑音を足さない"
    want = (x - s["betas"][0] / np.sqrt(1 - s["alpha_bar"][0]) * e) / np.sqrt(s["alphas"][0])
    assert np.allclose(a0, want)
    xs = np.zeros((20000, 2))
    got = m.step(xs, 100, np.zeros_like(xs), s, np.random.default_rng(0))
    assert abs(got.std() - np.sqrt(s["betas"][100])) < 0.01, "t ＞ 0 では、√beta[t] の大きさの雑音を足す"


def test_4_雑音から点を作る():
    m = load("diffusion")
    s = m.schedule()
    target = np.array([0.3, -0.2])

    def oracle(x, t):   # 本物の点が1つだけなら、混ざった雑音はこう計算できる
        ab = s["alpha_bar"][t]
        return (x - np.sqrt(ab) * target) / np.sqrt(1 - ab)

    x, snaps = m.sample(oracle, 500, s, np.random.default_rng(0), keep=(199, 50))
    assert x.shape == (500, 2)
    assert np.allclose(x.mean(0), target, atol=0.01) and x.std(0).max() < 0.02, \
        f"雑音を正しく当てられるなら、点は目的の場所に集まるはず：平均 {x.mean(0).round(3)}"
    assert set(snaps) == {199, 50} and snaps[199].std() > 0.8, "keep の時刻の途中の点も返そう（199 はまだ雑音）"
