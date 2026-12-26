"""開番地法（線形探査）のハッシュ表（A01-PROG-003-H1 の模範解答）。"""

EMPTY = object()      # 一度も使っていない
DELETED = object()    # 消した印（墓石）。探すときは通りすぎる


def bad_hash(s):
    """文字の番号を足すだけの、悪いハッシュ関数。"""
    return sum(map(ord, str(s)))


class HashTable:
    def __init__(self, hash_fn=hash, size=8):
        if size < 1 or size & (size - 1):
            raise ValueError("size は2のべき乗")
        self.hash_fn = hash_fn
        self.probes = 0
        self._reset(size)

    def _reset(self, size):
        self._keys = [EMPTY] * size
        self._vals = [None] * size
        self._n = 0          # 入っている数
        self._used = 0       # 入っている数 ＋ 墓石の数

    @property
    def capacity(self):
        return len(self._keys)

    def _find(self, key):
        """(場所, 見つかったか)。見つからないときは、入れるべき場所を返す。"""
        mask = self.capacity - 1
        i = self.hash_fn(key) & mask
        grave = None
        while True:
            self.probes += 1
            k = self._keys[i]
            if k is EMPTY:
                return (i if grave is None else grave), False
            if k is DELETED:
                if grave is None:
                    grave = i
            elif k == key:
                return i, True
            i = (i + 1) & mask

    def __setitem__(self, key, value):
        i, found = self._find(key)
        if found:
            self._vals[i] = value
            return
        if self._keys[i] is EMPTY:
            if (self._used + 1) * 3 > self.capacity * 2:
                self._grow()
                i, _ = self._find(key)
            self._used += 1
        self._keys[i], self._vals[i] = key, value
        self._n += 1

    def _grow(self):
        old = [(k, v) for k, v in zip(self._keys, self._vals) if k is not EMPTY and k is not DELETED]
        self._reset(self.capacity * 2)
        for k, v in old:
            i, _ = self._find(k)
            self._keys[i], self._vals[i] = k, v
            self._n += 1
            self._used += 1

    def __getitem__(self, key):
        i, found = self._find(key)
        if not found:
            raise KeyError(key)
        return self._vals[i]

    def __delitem__(self, key):
        i, found = self._find(key)
        if not found:
            raise KeyError(key)
        self._keys[i], self._vals[i] = DELETED, None
        self._n -= 1

    def __contains__(self, key):
        return self._find(key)[1]

    def __len__(self):
        return self._n

    def keys(self):
        return [k for k in self._keys if k is not EMPTY and k is not DELETED]
