"""比べた回数を数えるための入れ物。

    from counted import Counted, wrap
    a = wrap([3, 1, 2])          # [Counted(3), Counted(1), Counted(2)]
    Counted.reset()
    quicksort(a)
    print(Counted.count)         # 比べた回数（< を使った回数）
"""


class Counted:
    count = 0
    __slots__ = ("v",)

    def __init__(self, v):
        self.v = v

    def __lt__(self, other):
        Counted.count += 1
        return self.v < other.v

    def _only_lt(self, other):
        raise TypeError("比べるときは < だけを使ってください")

    __le__ = __gt__ = __ge__ = _only_lt

    def __repr__(self):
        return f"Counted({self.v!r})"

    @classmethod
    def reset(cls):
        cls.count = 0


def wrap(values):
    return [Counted(v) for v in values]


def unwrap(values):
    return [c.v for c in values]
