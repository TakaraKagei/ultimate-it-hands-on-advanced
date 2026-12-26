"""学習に使う2次元の形（14章12。最初からあるファイル）。

    import numpy as np, shapes
    pts, labels = shapes.dataset(4000, np.random.default_rng(0))   # カップと豆、半分ずつ

ラベル：0 ＝ カップ、1 ＝ 豆。点は、だいたい −1〜1 の範囲に入る。
"""

import numpy as np

NAMES = ["カップ", "豆"]


def _sample_path(segments, n, rng):
    """線分の列（各要素は (m, 2) の点列）の上から、長さに比例して n 点を選ぶ。"""
    pieces = []
    for seg in segments:
        d = np.linalg.norm(np.diff(seg, axis=0), axis=1)
        pieces += [(seg[i], seg[i + 1], d[i]) for i in range(len(d))]
    lengths = np.array([p[2] for p in pieces])
    idx = rng.choice(len(pieces), size=n, p=lengths / lengths.sum())
    u = rng.random(n)[:, None]
    a = np.array([pieces[i][0] for i in idx])
    b = np.array([pieces[i][1] for i in idx])
    return a + (b - a) * u


def cup(n, rng, noise=0.015):
    s = np.linspace(0, 1, 60)
    left = np.stack([-0.55 + 0.1 * s, 0.5 - 1.0 * s], 1)
    right = np.stack([0.35 - 0.1 * s, 0.5 - 1.0 * s], 1)
    bottom = np.stack([-0.45 + 0.7 * s, np.full_like(s, -0.5)], 1)
    rim = np.stack([-0.1 + 0.45 * np.cos(2 * np.pi * s), 0.5 + 0.08 * np.sin(2 * np.pi * s)], 1)
    a = np.linspace(-np.pi / 2, np.pi / 2, 60)
    handle = np.stack([0.32 + 0.25 * np.cos(a), 0.08 + 0.22 * np.sin(a)], 1)
    saucer = np.stack([-0.85 + 1.5 * s, -0.62 - 0.05 * np.sin(np.pi * s)], 1)
    pts = _sample_path([left, right, bottom, rim, handle, saucer], n, rng)
    return pts + rng.normal(0, noise, pts.shape)


def bean(n, rng, noise=0.015):
    s = np.linspace(0, 2 * np.pi, 120)
    outline = np.stack([0.5 * np.cos(s), 0.75 * np.sin(s)], 1)
    c = np.linspace(-1, 1, 60)
    crease = np.stack([0.12 * np.sin(np.pi * c), 0.62 * c], 1)
    pts = _sample_path([outline, crease], n, rng)
    rot = np.deg2rad(25)
    R = np.array([[np.cos(rot), -np.sin(rot)], [np.sin(rot), np.cos(rot)]])
    return pts @ R.T + rng.normal(0, noise, pts.shape)


def dataset(n, rng):
    """カップと豆を n // 2 点ずつ。(点 (n, 2), ラベル (n,)) を返す。"""
    pts = np.concatenate([cup(n // 2, rng), bean(n - n // 2, rng)])
    labels = np.array([0] * (n // 2) + [1] * (n - n // 2))
    order = rng.permutation(n)
    return pts[order], labels[order]
