"""A01-AIML-006-H2 のチェック内容。埋め込みは、このテストの中で手で作る。"""

import numpy as np

from helpers import load

ITEMS = ["ブレンド", "カフェラテ", "トースト", "ゆで卵", "マグカップ"]
E = np.array([
    [10.0, 1.0],     # ブレンド（よく出るので長い）
    [1.0, 0.2],      # カフェラテ（ブレンドと同じ向き、短い）
    [0.2, 3.0],      # トースト
    [0.1, 1.0],      # ゆで卵
    [0.0, 0.0],      # マグカップ（長さ0）
])
CAT = {"ブレンド": "コーヒー", "カフェラテ": "コーヒー", "トースト": "朝食", "ゆで卵": "朝食", "マグカップ": "物販"}


def test_1_長さをそろえる():
    m = load("search")
    N = m.normalize(E)
    assert np.allclose(np.linalg.norm(N[:4], axis=1), 1), "各行（商品ごと）の長さを1にそろえよう"
    assert np.allclose(N[4], 0), "長さ0の行は、0のままにしよう（0で割らない）"


def test_2_コサイン類似度の表():
    m = load("search")
    S = m.cosine_matrix(E)
    assert S.shape == (5, 5)
    assert np.allclose(np.diag(S)[:4], 1), "自分自身とのコサイン類似度は1のはずです"
    assert np.allclose(S, S.T), "表は対称のはずです"
    assert abs(S[0, 1] - (10 * 1 + 1 * 0.2) / (np.hypot(10, 1) * np.hypot(1, 0.2))) < 1e-9


def test_3_似ている順():
    m = load("search")
    got = m.most_similar(E, ITEMS, "トースト", k=2)
    assert [x for x, _ in got] == ["ゆで卵", "カフェラテ"], f"トーストに似ている順は ゆで卵、カフェラテ のはずですが、{got} でした"
    got = m.most_similar(E, ITEMS, "カフェラテ", k=4)
    assert got[0][0] == "ブレンド", "長さが違っても、向きが同じなら似ている（ブレンドが1位）"
    assert "カフェラテ" not in [x for x, _ in got], "自分自身は入れないようにしよう"
    assert len(got) == 4 and isinstance(got[0][1], float)


def test_4_種類で評価する():
    m = load("search")
    p = m.precision_at_k(E[:4], ITEMS[:4], CAT, k=1)
    assert abs(p - 1.0) < 1e-9, f"どの商品も、いちばん似ているのは同じ種類なので 1.0 のはずですが、{p} でした"
    p = m.precision_at_k(E[:4], ITEMS[:4], CAT, k=2)
    assert abs(p - 0.5) < 1e-9, f"上位2つのうち同じ種類は1つずつなので 0.5 のはずですが、{p} でした"
