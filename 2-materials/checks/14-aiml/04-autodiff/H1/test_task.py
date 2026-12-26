"""A01-AIML-004-H1 のチェック内容。"""

import math

from helpers import load


def num_grad(f, xs, i, eps=1e-6):
    up = list(xs); up[i] += eps
    down = list(xs); down[i] -= eps
    return (f(*up) - f(*down)) / (2 * eps)


def check_against_numeric(V, f_value, f_float, xs, label):
    vs = [V(x) for x in xs]
    out = f_value(*vs)
    assert math.isclose(out.data, f_float(*xs), rel_tol=1e-9), f"{label} の値が違います：{out.data}（正しくは {f_float(*xs)}）"
    out.backward()
    for i, v in enumerate(vs):
        want = num_grad(f_float, xs, i)
        assert math.isclose(v.grad, want, rel_tol=1e-5, abs_tol=1e-7), \
            f"{label} の {i + 1}番目の入力の勾配が違います：{v.grad:.6g}（数値微分では {want:.6g}）"


def test_1_足し算とかけ算():
    V = load("autodiff").Value
    a, b = V(2.0), V(-3.0)
    c = a * b + a
    assert math.isclose(c.data, -4.0), f"2 × (−3) + 2 は −4 のはずですが、{c.data} でした"
    c.backward()
    assert (a.grad, b.grad) == (-2.0, 2.0), f"a の勾配は b+1 = −2、b の勾配は a = 2 のはずですが、{a.grad}, {b.grad} でした"


def test_2_普通の数とまぜて計算できる():
    V = load("autodiff").Value
    x = V(3.0)
    y = 2 * x + 1 - x * 0.5
    z = 10 - y
    assert math.isclose(z.data, 10 - (6 + 1 - 1.5)), f"10 − (2x + 1 − 0.5x) の値が違います：{z.data}"
    z.backward()
    assert math.isclose(x.grad, -1.5), f"x の勾配は −1.5 のはずですが、{x.grad} でした（__radd__・__rmul__・__rsub__ はある？）"


def test_3_tanh_exp_log():
    V = load("autodiff").Value
    check_against_numeric(V, lambda a: a.tanh(), math.tanh, [0.7], "tanh(a)")
    check_against_numeric(V, lambda a: a.exp(), math.exp, [-0.3], "exp(a)")
    check_against_numeric(V, lambda a: a.log(), math.log, [2.5], "log(a)")


def test_4_同じ値を2回使う():
    V = load("autodiff").Value
    x = V(4.0)
    y = x * x
    y.backward()
    assert x.grad == 8.0, f"x × x の x の勾配は 2x = 8 のはずですが、{x.grad} でした。勾配は「足し」ていますか"


def test_5_道すじの長さが違う合流():
    V = load("autodiff").Value
    x = V(1.0)
    m = x + 1                  # 途中の値（m を通って x へ勾配が流れる）
    L = m + 2 * (3 * m)        # m から L への道は、短い道と長い道の2本
    L.backward()
    assert x.grad == 7.0, f"m = x + 1、L = m + 2·(3m) の x の勾配は 7 のはずですが、{x.grad} でした。配る順番はトポロジカル順の逆ですか"


def test_6_トポロジカル順():
    V = load("autodiff").Value
    x = V(1.0)
    m = x + 1
    p = 3 * m
    q = m * m
    L = p + q
    order = L.topo_order()
    assert order[-1] is L, "topo_order の最後は、自分（L）のはずです"
    pos = {id(v): i for i, v in enumerate(order)}
    assert len(pos) == len(order), "topo_order に、同じ Value が2回入っています"
    for v in order:
        for parent in v.parents:
            assert pos[id(parent)] < pos[id(v)], "親（材料）は、子（作ったもの）より前に並べよう"
    assert {id(x), id(m), id(p), id(q), id(L)} <= set(pos), "使ったすべての Value を入れよう"


def test_7_ニューロンと交差エントロピー():
    V = load("autodiff").Value

    def f_value(w1, w2, b):
        z = (w1 * 1.5 + w2 * -0.5 + b).tanh() * 2.0
        return (1 + z.exp()).log() - 1.0 * z

    def f_float(w1, w2, b):
        z = math.tanh(w1 * 1.5 + w2 * -0.5 + b) * 2.0
        return math.log(1 + math.exp(z)) - 1.0 * z

    check_against_numeric(V, f_value, f_float, [0.3, -0.8, 0.1], "1つのニューロンの損失")


def test_8_深いグラフ():
    V = load("autodiff").Value
    x = V(1.0)
    total = V(0.0)
    for _ in range(3000):
        total = total + x
    total.backward()
    assert x.grad == 3000.0, f"x を3000回足した合計の x の勾配は 3000 のはずですが、{x.grad} でした"
