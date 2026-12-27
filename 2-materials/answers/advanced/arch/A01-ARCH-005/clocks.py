"""A01-ARCH-005-H1 模範解答：ランポート時計とベクトル時計。"""


class Lamport:
    def __init__(self):
        self.t = 0

    def tick(self):
        """自分の中で何かが起きた。"""
        self.t += 1
        return self.t

    def send(self):
        """送るときも 1 つ進め、その値を相手に渡す。"""
        return self.tick()

    def recv(self, ts):
        """受け取ったら、自分と相手の大きいほう ＋ 1。"""
        self.t = max(self.t, ts) + 1
        return self.t


class VectorClock:
    def __init__(self, node, nodes):
        self.node = node
        self.v = {n: 0 for n in nodes}

    def tick(self):
        self.v[self.node] += 1
        return dict(self.v)

    def send(self):
        return self.tick()

    def recv(self, other):
        for n, c in other.items():
            self.v[n] = max(self.v.get(n, 0), c)
        return self.tick()


def compare(a, b):
    """ベクトル a と b の関係："before"（a が先）・"after"・"equal"・"concurrent"（どちらとも言えない）。"""
    keys = set(a) | set(b)
    le = all(a.get(k, 0) <= b.get(k, 0) for k in keys)
    ge = all(a.get(k, 0) >= b.get(k, 0) for k in keys)
    if le and ge:
        return "equal"
    if le:
        return "before"
    if ge:
        return "after"
    return "concurrent"


def lww(a, b):
    """最後に書いたほうを残す（last write wins）。a, b は (時刻, 店, 値)。時刻が同じなら店の名前で決める。"""
    return max(a, b, key=lambda x: (x[0], x[1]))
