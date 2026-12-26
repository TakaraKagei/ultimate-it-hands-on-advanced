"""ウィンドウ関数を自分で計算する（A01-DB-003-H2 の模範解答）。"""

FUNCS = ("row_number", "rank", "dense_rank", "lag", "sum", "avg", "count", "first_value", "last_value")


def window(rows, func, arg=None, partition_by=(), order_by=(), frame=None, offset=1, default=None):
    """rows（辞書のリスト）の各行に、ウィンドウ関数の値を計算して、同じ順のリストで返す。

    order_by：[(列, desc)]。frame：None（既定）か ("rows", 始まり, 終わり)。
      始まり・終わりは今の行からの位置（-2 は2行前、0 は今の行、None はいちばん端）。
    既定の枠：order_by があれば「最初から、今の行と並びが同じ行（ピア）まで」、なければパーティション全体。
    """
    if func not in FUNCS:
        raise ValueError(func)
    out = [None] * len(rows)
    groups = {}
    for i, r in enumerate(rows):
        groups.setdefault(tuple(r[c] for c in partition_by), []).append(i)
    for idx in groups.values():
        idx = sort_rows(rows, idx, order_by)
        okey = [tuple(rows[i][c] for c, _ in order_by) for i in idx]
        n = len(idx)
        for pos, i in enumerate(idx):
            if func == "row_number":
                out[i] = pos + 1
            elif func == "rank":
                out[i] = okey.index(okey[pos]) + 1
            elif func == "dense_rank":
                out[i] = len(dict.fromkeys(okey[:pos + 1]))
            elif func == "lag":
                j = pos - offset
                out[i] = rows[idx[j]][arg] if 0 <= j < n else default
            else:
                lo, hi = bounds(pos, n, okey, order_by, frame)
                vals = [rows[idx[j]][arg] for j in range(lo, hi + 1)] if lo <= hi else []
                out[i] = aggregate(func, vals)
    return out


def sort_rows(rows, idx, order_by):
    """order_by の後ろの列から順に、安定な並べ替えを重ねる（desc は逆順）。"""
    idx = list(idx)
    for col, desc in reversed(list(order_by)):
        idx.sort(key=lambda i: rows[i][col], reverse=desc)
    return idx


def bounds(pos, n, okey, order_by, frame):
    if frame is None:
        if not order_by:
            return 0, n - 1
        hi = pos
        while hi + 1 < n and okey[hi + 1] == okey[pos]:
            hi += 1
        return 0, hi
    kind, start, end = frame
    if kind != "rows":
        raise ValueError(kind)
    lo = 0 if start is None else max(0, pos + start)
    hi = n - 1 if end is None else min(n - 1, pos + end)
    return lo, hi


def aggregate(func, vals):
    vals_nn = [v for v in vals if v is not None]
    if func == "count":
        return len(vals_nn)
    if func == "first_value":
        return vals[0] if vals else None
    if func == "last_value":
        return vals[-1] if vals else None
    if not vals_nn:
        return None
    if func == "sum":
        return sum(vals_nn)
    return sum(vals_nn) / len(vals_nn)
