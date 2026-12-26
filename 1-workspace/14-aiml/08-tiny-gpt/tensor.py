"""配列の自動微分。14章04の Value を、NumPy の配列に広げたもの（最初からあるファイル。読んでから使おう）。

Value は1つの数を持ったが、Tensor は配列を持つ。考え方は同じ：
  - 計算するたびに、親（入力）と「勾配を親に返す関数」（_backward）を覚える
  - backward() で、結果から入力へ、逆の順番に勾配を返す
  - 勾配は「＝」ではなく「＋＝」で足す。だから、学習の1回ごとに勾配を0に戻す必要がある
"""

import numpy as np


def _unbroadcast(g: np.ndarray, shape: tuple) -> np.ndarray:
    """ブロードキャストで広がった向きの勾配を足して、元の形に戻す。"""
    while g.ndim > len(shape):
        g = g.sum(axis=0)
    for i, s in enumerate(shape):
        if s == 1 and g.shape[i] != 1:
            g = g.sum(axis=i, keepdims=True)
    return g


class Tensor:
    def __init__(self, data, parents: tuple = (), op: str = ""):
        self.data = np.asarray(data, dtype=np.float64)
        self.grad = np.zeros_like(self.data)
        self._parents = parents
        self._backward = lambda: None
        self.op = op

    @property
    def shape(self) -> tuple:
        return self.data.shape

    def __repr__(self) -> str:
        return f"Tensor(shape={self.shape}, op={self.op!r})"

    # ---------------------------------------------------------------- 四則演算・行列の積
    def __add__(self, other):
        other = other if isinstance(other, Tensor) else Tensor(other)
        out = Tensor(self.data + other.data, (self, other), "+")

        def _backward():
            self.grad += _unbroadcast(out.grad, self.shape)
            other.grad += _unbroadcast(out.grad, other.shape)

        out._backward = _backward
        return out

    __radd__ = __add__

    def __mul__(self, other):
        other = other if isinstance(other, Tensor) else Tensor(other)
        out = Tensor(self.data * other.data, (self, other), "*")

        def _backward():
            self.grad += _unbroadcast(out.grad * other.data, self.shape)
            other.grad += _unbroadcast(out.grad * self.data, other.shape)

        out._backward = _backward
        return out

    __rmul__ = __mul__

    def __neg__(self):
        return self * -1.0

    def __sub__(self, other):
        return self + (-other if isinstance(other, Tensor) else Tensor(-np.asarray(other)))

    def __matmul__(self, other):
        out = Tensor(self.data @ other.data, (self, other), "@")

        def _backward():
            self.grad += _unbroadcast(out.grad @ np.swapaxes(other.data, -1, -2), self.shape)
            other.grad += _unbroadcast(np.swapaxes(self.data, -1, -2) @ out.grad, other.shape)

        out._backward = _backward
        return out

    # ---------------------------------------------------------------- 形を変える
    def reshape(self, *shape):
        out = Tensor(self.data.reshape(*shape), (self,), "reshape")

        def _backward():
            self.grad += out.grad.reshape(self.shape)

        out._backward = _backward
        return out

    def transpose(self, *axes):
        out = Tensor(self.data.transpose(*axes), (self,), "transpose")
        inverse = np.argsort(axes)

        def _backward():
            self.grad += out.grad.transpose(*inverse)

        out._backward = _backward
        return out

    # ---------------------------------------------------------------- 関数
    def gelu(self):
        """GELU（GPT で使われる活性化関数。tanh を使った近似式）。"""
        x = self.data
        k = np.sqrt(2 / np.pi)
        t = np.tanh(k * (x + 0.044715 * x**3))
        out = Tensor(0.5 * x * (1 + t), (self,), "gelu")

        def _backward():
            d = 0.5 * (1 + t) + 0.5 * x * (1 - t**2) * k * (1 + 3 * 0.044715 * x**2)
            self.grad += out.grad * d

        out._backward = _backward
        return out

    def softmax(self, axis: int = -1):
        x = self.data - self.data.max(axis=axis, keepdims=True)
        e = np.exp(x)
        y = e / e.sum(axis=axis, keepdims=True)
        out = Tensor(y, (self,), "softmax")

        def _backward():
            g = out.grad
            self.grad += y * (g - (g * y).sum(axis=axis, keepdims=True))

        out._backward = _backward
        return out

    def masked_fill(self, mask: np.ndarray, value: float):
        """mask が True のところを value にする（そこには勾配が流れない）。"""
        out = Tensor(np.where(mask, value, self.data), (self,), "masked_fill")

        def _backward():
            self.grad += np.where(mask, 0.0, out.grad)

        out._backward = _backward
        return out

    def sum(self):
        out = Tensor(self.data.sum(), (self,), "sum")

        def _backward():
            self.grad += np.broadcast_to(out.grad, self.shape)

        out._backward = _backward
        return out

    def mean(self):
        return self.sum() * (1.0 / self.data.size)

    # ---------------------------------------------------------------- 逆伝播
    def backward(self) -> None:
        order, seen, stack = [], set(), [(self, False)]
        while stack:
            v, parents_done = stack.pop()
            if parents_done:
                order.append(v)
                continue
            if id(v) in seen:
                continue
            seen.add(id(v))
            stack.append((v, True))
            for p in v._parents:
                if id(p) not in seen:
                    stack.append((p, False))
        self.grad = np.ones_like(self.data)
        for v in reversed(order):
            v._backward()


# -------------------------------------------------------------------- 複数の入力を取る関数
def take(table: Tensor, idx: np.ndarray) -> Tensor:
    """埋め込み：番号の配列 idx で、表 table の行を引く（14章06と同じ）。"""
    out = Tensor(table.data[idx], (table,), "take")

    def _backward():
        np.add.at(table.grad, idx, out.grad)

    out._backward = _backward
    return out


def layer_norm(x: Tensor, gamma: Tensor, beta: Tensor, eps: float = 1e-5) -> Tensor:
    """最後の向きで、平均0・分散1にそろえてから、gamma 倍して beta を足す。"""
    mu = x.data.mean(axis=-1, keepdims=True)
    inv = 1.0 / np.sqrt(x.data.var(axis=-1, keepdims=True) + eps)
    xhat = (x.data - mu) * inv
    out = Tensor(gamma.data * xhat + beta.data, (x, gamma, beta), "layer_norm")

    def _backward():
        g = out.grad
        n = x.shape[-1]
        dxhat = g * gamma.data
        x.grad += inv / n * (n * dxhat - dxhat.sum(-1, keepdims=True) - xhat * (dxhat * xhat).sum(-1, keepdims=True))
        gamma.grad += _unbroadcast(g * xhat, gamma.shape)
        beta.grad += _unbroadcast(g, beta.shape)

    out._backward = _backward
    return out


def cross_entropy(logits: Tensor, targets: np.ndarray) -> Tensor:
    """logits（…, 語彙の数）と、正解の番号 targets（…）から、平均の交差エントロピーを返す。"""
    z = logits.data - logits.data.max(axis=-1, keepdims=True)
    logp = z - np.log(np.exp(z).sum(axis=-1, keepdims=True))
    flat_logp = logp.reshape(-1, logp.shape[-1])
    flat_t = targets.reshape(-1)
    n = len(flat_t)
    out = Tensor(-flat_logp[np.arange(n), flat_t].mean(), (logits,), "cross_entropy")

    def _backward():
        p = np.exp(flat_logp)
        p[np.arange(n), flat_t] -= 1
        logits.grad += (p / n).reshape(logits.shape) * out.grad

    out._backward = _backward
    return out
