"""ジェネリクス（A01-PROG-005-H1 の模範解答）。"""

from collections.abc import Callable, Hashable, Iterable, Sequence
from dataclasses import dataclass


def first[T](xs: Sequence[T]) -> T | None:
    return xs[0] if xs else None


def group_by[T, K: Hashable](items: Iterable[T], key: Callable[[T], K]) -> dict[K, list[T]]:
    out: dict[K, list[T]] = {}
    for x in items:
        out.setdefault(key(x), []).append(x)
    return out


@dataclass(frozen=True)
class Page[T]:
    items: tuple[T, ...]
    total: int

    def map[U](self, f: Callable[[T], U]) -> "Page[U]":
        return Page(tuple(f(x) for x in self.items), self.total)


class Cache[K: Hashable, V]:
    def __init__(self, limit: int = 128) -> None:
        if limit < 1:
            raise ValueError("limit は1以上")
        self.limit = limit
        self._data: dict[K, V] = {}

    def get(self, key: K) -> V | None:
        if key not in self._data:
            return None
        v = self._data.pop(key)
        self._data[key] = v          # 使ったものを後ろへ（いちばん古いものが先頭に残る）
        return v

    def put(self, key: K, value: V) -> None:
        self._data.pop(key, None)
        self._data[key] = value
        if len(self._data) > self.limit:
            del self._data[next(iter(self._data))]

    def __len__(self) -> int:
        return len(self._data)
