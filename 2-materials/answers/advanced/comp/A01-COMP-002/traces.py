"""住所の並び（トレース）を作り、キャッシュの階層で時間を見積もる（A01-COMP-002-H2 の模範解答）。"""


def sattolo(n, rng):
    """0〜n-1 を並べ替えた next を返す。0 から next をたどると、n 個すべてを1回ずつ通って 0 に戻る。"""
    nxt = list(range(n))
    for i in range(n - 1, 0, -1):
        j = int(rng.integers(0, i))      # 0 ≦ j < i（i 自身は選ばない）
        nxt[i], nxt[j] = nxt[j], nxt[i]
    return nxt


def chase(n_bytes, slot, rng, rounds=2):
    """n_bytes を slot バイトずつの区画に分け、sattolo の順にたどったときの住所を rounds 周分返す。"""
    n = max(2, n_bytes // slot)
    nxt = sattolo(n, rng)
    addrs = []
    i = 0
    for _ in range(rounds * n):
        addrs.append(i * slot)
        i = nxt[i]
    return addrs


def sequential(n_bytes, elem=8, rounds=1):
    """0 から elem バイトずつ、n_bytes の手前まで進む住所を rounds 周分返す。"""
    one = list(range(0, n_bytes, elem))
    return one * rounds


def matrix(n, elem=8, order="row"):
    """n×n の表（1行ずつ並ぶ）を、order＝"row" なら行の順、"col" なら列の順に読む住所を返す。"""
    if order == "row":
        return [(i * n + j) * elem for i in range(n) for j in range(n)]
    if order == "col":
        return [(i * n + j) * elem for j in range(n) for i in range(n)]
    raise ValueError("order は 'row' か 'col'")


def hierarchy_time(levels, mem_ns, addrs, warmup=0):
    """levels ＝ [(キャッシュ, ヒットしたときの時間), …]（近い順）。1回あたりの平均の時間を返す。

    近いキャッシュから順に探し、最初にヒットした段の時間を使う。どこにもなければ mem_ns。
    探してミスした段には、そのデータを入れる（access がそうする）。warmup 番目より前は数えない。
    """
    total = 0.0
    count = 0
    for i, a in enumerate(addrs):
        t = mem_ns
        for cache, ns in levels:
            if cache.access(a):
                t = ns
                break
        if i >= warmup:
            total += t
            count += 1
    return total / max(1, count)
