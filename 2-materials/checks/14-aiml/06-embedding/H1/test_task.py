"""A01-AIML-006-H1 のチェック内容。"""

import numpy as np

from helpers import TARGET, load

ORDERS = [["a", "b", "c"], ["a", "b"], ["c", "d"], ["a"]]


def test_1_語彙():
    m = load("embed")
    items, index, counts = m.build_vocab(ORDERS)
    assert items == ["a", "b", "c", "d"], f"商品は多い順、同じなら名前順のはずです：{items}"
    assert index == {"a": 0, "b": 1, "c": 2, "d": 3}
    assert list(counts) == [3, 2, 2, 1]


def test_2_組を作る():
    m = load("embed")
    _, index, _ = m.build_vocab(ORDERS)
    pairs = m.make_pairs(ORDERS, index)
    assert pairs.shape == (10, 2), f"組は 6 + 2 + 2 = 10 個（順番つき）のはずですが、{pairs.shape} でした"
    got = sorted(map(tuple, pairs.tolist()))
    assert got == sorted([(0, 1), (0, 2), (1, 0), (1, 2), (2, 0), (2, 1), (0, 1), (1, 0), (2, 3), (3, 2)])


def test_3_データを読む():
    m = load("embed")
    orders = m.load_orders(TARGET / "data" / "orders.csv")
    assert len(orders) == 13694 and all(len(o) >= 2 for o in orders), "注文は 13694 件、どれも2つ以上の商品のはずです"
    assert orders[0] == ["アイスラテ", "チーズケーキ"], f"1件目は ['アイスラテ', 'チーズケーキ'] のはずですが、{orders[0]} でした"


def test_4_重みの形と再現性():
    m = load("embed")
    a, b = m.init(5, 3, seed=2), m.init(5, 3, seed=2)
    assert a["W_in"].shape == (5, 3) and a["W_out"].shape == (5, 3)
    assert np.array_equal(a["W_in"], b["W_in"]) and np.array_equal(a["W_out"], b["W_out"]), "同じ seed なら同じ重みになるはずです"


def test_5_損失と勾配():
    m = load("embed")
    rng = np.random.default_rng(0)
    params = {"W_in": rng.normal(0, 0.5, (6, 3)), "W_out": rng.normal(0, 0.5, (6, 3))}
    c, o = np.array([0, 1, 2, 0]), np.array([3, 4, 5, 3])
    neg = np.array([[1, 2], [0, 5], [3, 3], [4, 1]])
    loss, grads = m.loss_and_grads(params, c, o, neg)
    v, u, un = params["W_in"][c], params["W_out"][o], params["W_out"][neg]
    sp, sn = np.sum(v * u, 1), np.einsum("bd,bkd->bk", v, un)
    want = np.mean(np.log(1 + np.exp(-sp)) + np.sum(np.log(1 + np.exp(sn)), 1))
    assert abs(loss - want) < 1e-9, f"損失は {want:.6f} のはずですが、{loss:.6f} でした"
    eps = 1e-6
    for name in ["W_in", "W_out"]:
        for idx in np.ndindex(params[name].shape):
            old = params[name][idx]
            params[name][idx] = old + eps
            up = m.loss_and_grads(params, c, o, neg)[0]
            params[name][idx] = old - eps
            down = m.loss_and_grads(params, c, o, neg)[0]
            params[name][idx] = old
            num = (up - down) / (2 * eps)
            assert abs(grads[name][idx] - num) < 1e-6, \
                f"{name}{list(idx)} の勾配が数値微分と合いません（{grads[name][idx]:.6f} と {num:.6f}）。同じ行が何度も出るときは足し合わせよう"


def test_6_学習すると似た商品が近くなる():
    m = load("embed")
    orders = m.load_orders(TARGET / "data" / "orders.csv")
    items, index, counts = m.build_vocab(orders)
    pairs = m.make_pairs(orders, index)
    params, history = m.train(pairs, counts, dim=8, epochs=4)
    assert len(history) == 4 and history[-1] < history[0], f"損失は下がるはずです：{history}"
    E = params["W_in"] / np.linalg.norm(params["W_in"], axis=1, keepdims=True)
    sims = E @ E.T
    hot = {"ブレンド", "アメリカーノ", "カフェラテ", "カプチーノ", "エスプレッソ"}
    for q in ["ブレンド", "カフェラテ"]:
        order = [items[i] for i in np.argsort(-sims[index[q]]) if items[i] != q]
        assert order[0] in hot, f"{q} にいちばん似ている商品は、ホットコーヒーのはずですが、{order[0]} でした"
