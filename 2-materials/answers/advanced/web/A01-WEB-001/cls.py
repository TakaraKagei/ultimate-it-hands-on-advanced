"""レイアウトのずれ（CLS）と、指標の目安（A01-WEB-001-H1 の模範解答）。四角は (x, y, 幅, 高さ)。"""

import math

GOOD = {"lcp": 2500, "inp": 200, "cls": 0.1}


def clip(r, vw, vh):
    x, y, w, h = r
    x1, y1, x2, y2 = max(0, x), max(0, y), min(vw, x + w), min(vh, y + h)
    if x2 <= x1 or y2 <= y1:
        return None
    return (x1, y1, x2 - x1, y2 - y1)


def union_area(rects):
    rects = [r for r in rects if r and r[2] > 0 and r[3] > 0]
    xs = sorted({v for x, _, w, _ in rects for v in (x, x + w)})
    total = 0
    for a, b in zip(xs, xs[1:]):
        spans = sorted((y, y + h) for x, y, w, h in rects if x <= a and x + w >= b)
        covered, end = 0, None
        for s, e in spans:
            if end is None or s > end:
                covered += e - s
                end = e
            elif e > end:
                covered += e - end
                end = e
        total += covered * (b - a)
    return total


def shift_score(viewport, moves):
    """moves：(前の四角, 後の四角) のリスト。始まりの位置が変わったものだけが、ずれた要素。"""
    vw, vh = viewport
    moved = [(a, b) for a, b in moves if (a[0], a[1]) != (b[0], b[1])]
    if not moved:
        return 0.0, 0.0, 0.0
    impact = union_area([clip(r, vw, vh) for ab in moved for r in ab]) / (vw * vh)
    dist = max(max(abs(b[0] - a[0]), abs(b[1] - a[1])) for a, b in moved) / max(vw, vh)
    dist = min(dist, 1.0)
    return impact, dist, impact * dist


def cls(entries, gap=1000, max_window=5000):
    """entries：(時刻ミリ秒, 値, 直前に操作があったか)。(CLS, [(始まり, 終わり, 合計)]) を返す。"""
    windows = []
    for t, v, recent in sorted(entries):
        if recent:
            continue
        if windows and t - windows[-1][1] < gap and t - windows[-1][0] < max_window:
            s, _, total = windows[-1]
            windows[-1] = (s, t, total + v)
        else:
            windows.append((t, t, v))
    return (max((w[2] for w in windows), default=0.0), windows)


def p75(values):
    """75パーセンタイル（小さい順に並べ、ceil(0.75×n) 番目）。"""
    s = sorted(values)
    if not s:
        raise ValueError("値がない")
    return s[math.ceil(0.75 * len(s)) - 1]


def is_good(metric, value):
    return value <= GOOD[metric]
