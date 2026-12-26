"""クイックソート・ヒープソート・マージソート（A01-PROG-004-H1 の模範解答）。比べるのは < だけ。"""

import random


def quicksort(a, rng=None):
    """その場で並べる。ピボットは乱数で選び、3つに分ける。小さいほうだけ再帰する。"""
    rng = rng or random.Random()
    lo, hi = 0, len(a) - 1
    _quick(a, lo, hi, rng)


def _quick(a, lo, hi, rng):
    while lo < hi:
        p = a[rng.randint(lo, hi)]
        lt, i, gt = lo, lo, hi           # a[lo:lt] < p、a[lt:i] == p、a[gt+1:hi+1] > p
        while i <= gt:
            if a[i] < p:
                a[lt], a[i] = a[i], a[lt]
                lt += 1
                i += 1
            elif p < a[i]:
                a[i], a[gt] = a[gt], a[i]
                gt -= 1
            else:
                i += 1
        if lt - lo < hi - gt:            # 小さいほうを再帰、大きいほうはループで
            _quick(a, lo, lt - 1, rng)
            lo = gt + 1
        else:
            _quick(a, gt + 1, hi, rng)
            hi = lt - 1


def heapsort(a):
    """その場で並べる。最大ヒープを作り、根を後ろへ送る。"""
    n = len(a)
    for i in range(n // 2 - 1, -1, -1):
        _sift(a, i, n)
    for end in range(n - 1, 0, -1):
        a[0], a[end] = a[end], a[0]
        _sift(a, 0, end)


def _sift(a, i, n):
    while True:
        big = i
        for c in (2 * i + 1, 2 * i + 2):
            if c < n and a[big] < a[c]:
                big = c
        if big == i:
            return
        a[i], a[big] = a[big], a[i]
        i = big


def mergesort(a):
    """新しいリストを返す。同じ値は元の順を保つ（安定）。"""
    if len(a) <= 1:
        return list(a)
    mid = len(a) // 2
    left, right = mergesort(a[:mid]), mergesort(a[mid:])
    out, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if right[j] < left[i]:
            out.append(right[j])
            j += 1
        else:
            out.append(left[i])
            i += 1
    out += left[i:]
    out += right[j:]
    return out
