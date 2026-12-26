"""山田さんの「1日の注文を時刻の順に並べる」（月末だけ、とても遅いと言われている）。

山田さんのメモ：
- クイックソートは O(n log n) なので、いちばん速い
- sorted() は中身が分からないので、自分で書いたほうが安心
- 再帰が深すぎるとエラーが出たので、上限を10万に上げた
- テストでは、ばらばらの注文100件で速かった
"""

import sys

sys.setrecursionlimit(100000)


def quicksort(orders):
    if len(orders) <= 1:
        return orders
    pivot = orders[0]
    left = [o for o in orders[1:] if o["t"] < pivot["t"]]
    right = [o for o in orders[1:] if not o["t"] < pivot["t"]]
    return quicksort(left) + [pivot] + quicksort(right)


def daily(orders):
    """データベースから時刻の順に取ってきた注文を、念のため並べ直す。"""
    return quicksort(orders)
