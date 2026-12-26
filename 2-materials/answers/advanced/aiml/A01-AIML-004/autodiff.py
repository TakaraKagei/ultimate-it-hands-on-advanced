"""スカラーの自動微分（A01-AIML-004-H1 の模範解答）。

計算するたびに「何と何から、どの計算で作ったか」を覚えておき（計算グラフ）、
backward() で、出力から入力へ向かって、連鎖律で勾配を配る。
"""

import math


class Value:
    """1つの数と、その勾配（最後の出力をこの数で微分した値）を持つ。"""

    def __init__(self, data: float, parents: tuple["Value", ...] = (), op: str = "") -> None:
        self.data = float(data)
        self.grad = 0.0
        self.parents = tuple(parents)
        self.op = op
        self._backward = lambda: None   # 自分の勾配を、親へ配る関数（計算ごとに中身が違う）

    def __repr__(self) -> str:
        return f"Value(data={self.data:.4g}, grad={self.grad:.4g})"

    @staticmethod
    def wrap(x: "Value | float") -> "Value":
        return x if isinstance(x, Value) else Value(x)

    # ---- 計算（順伝播）と、その微分（逆伝播）を、ペアで書く ----
    def __add__(self, other: "Value | float") -> "Value":
        other = Value.wrap(other)
        out = Value(self.data + other.data, (self, other), "+")

        def _backward() -> None:
            # 足し算の微分は1。受け取った勾配を、そのまま両方へ配る
            self.grad += out.grad
            other.grad += out.grad

        out._backward = _backward
        return out

    def __mul__(self, other: "Value | float") -> "Value":
        other = Value.wrap(other)
        out = Value(self.data * other.data, (self, other), "*")

        def _backward() -> None:
            # かけ算の微分は「相手の値」
            self.grad += other.data * out.grad
            other.grad += self.data * out.grad

        out._backward = _backward
        return out

    def __radd__(self, other: float) -> "Value":   # 3 + v のように、左が普通の数のとき
        return self + other

    def __rmul__(self, other: float) -> "Value":
        return self * other

    def __neg__(self) -> "Value":
        return self * -1

    def __sub__(self, other: "Value | float") -> "Value":
        return self + (-Value.wrap(other))

    def __rsub__(self, other: float) -> "Value":
        return Value.wrap(other) + (-self)

    def tanh(self) -> "Value":
        t = math.tanh(self.data)
        out = Value(t, (self,), "tanh")

        def _backward() -> None:
            self.grad += (1 - t * t) * out.grad

        out._backward = _backward
        return out

    def exp(self) -> "Value":
        e = math.exp(self.data)
        out = Value(e, (self,), "exp")

        def _backward() -> None:
            self.grad += e * out.grad

        out._backward = _backward
        return out

    def log(self) -> "Value":
        out = Value(math.log(self.data), (self,), "log")

        def _backward() -> None:
            self.grad += out.grad / self.data

        out._backward = _backward
        return out

    # ---- 逆伝播 ----
    def topo_order(self) -> list["Value"]:
        """自分を作るのに使ったすべての Value を、「親が必ず子より前」の順（トポロジカル順）で返す。

        深いグラフでも止まらないよう、再帰ではなく、自分でスタックを持って調べる。
        """
        order: list[Value] = []
        seen: set[int] = set()
        stack: list[tuple[Value, bool]] = [(self, False)]
        while stack:
            v, parents_done = stack.pop()
            if parents_done:
                order.append(v)
                continue
            if id(v) in seen:
                continue
            seen.add(id(v))
            stack.append((v, True))
            stack.extend((p, False) for p in v.parents if id(p) not in seen)
        return order

    def backward(self) -> None:
        """自分（ふつうは損失）の勾配を1として、トポロジカル順の逆に、勾配を配っていく。"""
        self.grad = 1.0
        for v in reversed(self.topo_order()):
            v._backward()
