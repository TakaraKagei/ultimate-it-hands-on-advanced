"""山田さんの並べ替えを直した版（R1 の答え合わせ用）。"""

import operator


def daily(orders):
    """時刻の順に並べた新しいリスト。すでに並んでいれば、ほぼ n 回の比較ですむ。同じ時刻は元の順。"""
    return sorted(orders, key=operator.itemgetter("t"))
