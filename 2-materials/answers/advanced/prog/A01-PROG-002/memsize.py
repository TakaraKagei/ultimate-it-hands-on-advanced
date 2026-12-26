"""中までたどったメモリの大きさと、__slots__ の行（A01-PROG-002-H1 の模範解答）。"""

import sys
import types

SKIP = (type, types.ModuleType, types.FunctionType, types.BuiltinFunctionType, types.MethodType)


def deep_size(obj, seen=None):
    """obj と、そこからたどれるもの（dict・list・tuple・set・frozenset の中身、インスタンスの属性）を
    合わせたバイト数。同じものは1回だけ数え、型・モジュール・関数はたどらない。"""
    if seen is None:
        seen = set()
    if id(obj) in seen or isinstance(obj, SKIP):
        return 0
    seen.add(id(obj))
    size = sys.getsizeof(obj)
    if isinstance(obj, dict):
        for k, v in obj.items():
            size += deep_size(k, seen) + deep_size(v, seen)
    elif isinstance(obj, (list, tuple, set, frozenset)):
        for x in obj:
            size += deep_size(x, seen)
    else:
        d = getattr(obj, "__dict__", None)
        if isinstance(d, dict):
            size += deep_size(d, seen)
        for cls in type(obj).__mro__:
            for name in cls.__dict__.get("__slots__", ()):
                if hasattr(obj, name):
                    size += deep_size(getattr(obj, name), seen)
    return size


class Row:
    __slots__ = ("store", "path", "status", "ms")

    def __init__(self, store, path, status, ms):
        self.store, self.path, self.status, self.ms = store, path, status, ms

    def __eq__(self, other):
        return isinstance(other, Row) and all(getattr(self, k) == getattr(other, k) for k in self.__slots__)

    def __repr__(self):
        return f"Row({self.store!r}, {self.path!r}, {self.status!r}, {self.ms!r})"


def to_row(d):
    return Row(sys.intern(d["store"]), sys.intern(d["path"]), d["status"], d["ms"])
