"""振り分け先を選ぶ（A01-NET-005-H1 の模範解答）。"""

import random
import threading


class Pool:
    """振り分け先の集まり。strategy は rr（順番）・least（接続の少ない順）・random・p2c（2つ選んで少ないほう）。"""

    STRATEGIES = ("rr", "least", "random", "p2c")

    def __init__(self, backends, strategy="rr", rng=None):
        if not backends:
            raise ValueError("振り分け先が空")
        if strategy not in self.STRATEGIES:
            raise ValueError(f"strategy は {self.STRATEGIES} のどれか：{strategy}")
        self.backends = list(backends)
        self.strategy = strategy
        self.rng = rng or random.Random()
        self.up = {b: True for b in self.backends}
        self.active = {b: 0 for b in self.backends}
        self._next = 0
        self._lock = threading.Lock()

    def set_up(self, backend, up):
        with self._lock:
            self.up[backend] = bool(up)

    def healthy(self):
        return [b for b in self.backends if self.up[b]]

    def pick(self):
        """使える振り分け先を1つ選ぶ。全部止まっていれば None。"""
        with self._lock:
            ok = [b for b in self.backends if self.up[b]]
            if not ok:
                return None
            if self.strategy == "rr":
                for _ in range(len(self.backends)):
                    b = self.backends[self._next % len(self.backends)]
                    self._next += 1
                    if self.up[b]:
                        return b
            if self.strategy == "least":
                k = self._next % len(ok)
                self._next += 1
                order = ok[k:] + ok[:k]                           # 同じ数なら、順番に回す
                return min(order, key=lambda b: self.active[b])
            if self.strategy == "random":
                return self.rng.choice(ok)
            if len(ok) == 1:
                return ok[0]
            a, b = self.rng.sample(ok, 2)
            return b if self.active[b] < self.active[a] else a

    def acquire(self, backend):
        with self._lock:
            self.active[backend] += 1

    def release(self, backend):
        with self._lock:
            if self.active[backend] <= 0:
                raise ValueError(f"{backend} の接続の数が0より少なくなる")
            self.active[backend] -= 1
