"""CPUのキャッシュを、小さく作る（A01-COMP-002-H1 の模範解答）。"""


class Cache:
    """大きさ size バイト、ライン line バイト、ways 方向のセット・アソシアティブのキャッシュ。

    住所 → ブロック番号（住所 // line）→ セットの番号（ブロック番号 % セットの数）。
    1つのセットには ways 個まで入り、あふれたら、いちばん長く使っていないもの（LRU）を追い出す。
    """

    def __init__(self, size, line=64, ways=8):
        if size % (line * ways):
            raise ValueError("size は line × ways で割り切れる大きさにしてください")
        self.line = line
        self.ways = ways
        self.n_sets = size // (line * ways)
        self.sets = [[] for _ in range(self.n_sets)]   # 各セット：古い順のタグのリスト
        self.hits = 0
        self.misses = 0

    def access(self, addr):
        """住所 addr を読む。キャッシュにあれば True（ヒット）、なければ入れて False（ミス）。"""
        block = addr // self.line
        s = self.sets[block % self.n_sets]
        tag = block // self.n_sets
        if tag in s:
            s.remove(tag)
            s.append(tag)
            self.hits += 1
            return True
        s.append(tag)
        if len(s) > self.ways:
            s.pop(0)
        self.misses += 1
        return False


def miss_rate(cache, addrs, warmup=0):
    """addrs を順に読み、warmup 番目（0から数える）より後の、ミスの割合を返す。"""
    miss = 0
    count = 0
    for i, a in enumerate(addrs):
        hit = cache.access(a)
        if i >= warmup:
            count += 1
            miss += not hit
    return miss / max(1, count)
