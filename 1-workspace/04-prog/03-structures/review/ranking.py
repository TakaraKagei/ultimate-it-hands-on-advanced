"""山田さんの「人気の品のランキング」（注文が来るたびに、上位10品を画面に出す）。

山田さんのメモ：
- dict は O(1) なので、数えるのは速い
- ItemKey のハッシュは、店ごとに分かれていれば十分
- 直近の注文は1000件しか持たないので、pop(0) で問題ない
- 欲しいのは10件だけなので、毎回並べ替えても速い
- 同じ注文が2回届くことがあるので、見た注文の番号を覚えておく
"""


class ItemKey:
    def __init__(self, store, code):
        self.store, self.code = store, code

    def __eq__(self, other):
        return (self.store, self.code) == (other.store, other.code)

    def __hash__(self):
        return hash(self.store)


def run(orders):
    counts, recent, seen = {}, [], []
    shown = None
    for o in orders:
        if o["id"] in seen:
            continue
        seen.append(o["id"])
        key = ItemKey(o["store"], o["code"])
        counts[key] = counts.get(key, 0) + 1
        recent.append(o)
        if len(recent) > 1000:
            recent.pop(0)
        shown = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[:10]
    return [((k.store, k.code), n) for k, n in shown]
