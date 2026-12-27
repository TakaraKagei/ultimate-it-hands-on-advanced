"""A01-CAP-006-H1 模範解答：よくある質問を探す（文字 2 つずつの TF-IDF と、探す力の評価）。"""

import math
import re
import unicodedata
from collections import Counter
from pathlib import Path


def grams(text):
    """NFKC でそろえ、小文字にし、空白と記号を除いて、2 文字ずつのかたまりのリストにする。"""
    t = re.sub(r"[\s、。！？「」（）・:：,.!?#]", "", unicodedata.normalize("NFKC", text).lower())
    return [t[i:i + 2] for i in range(len(t) - 1)]


def load_docs(folder):
    return {p.stem: p.read_text(encoding="utf-8") for p in sorted(Path(folder).glob("*.md"))}


class Index:
    def __init__(self, docs):
        self.ids = list(docs)
        tfs = {d: Counter(grams(t)) for d, t in docs.items()}
        n = len(docs)
        df = Counter(g for tf in tfs.values() for g in tf)
        self.idf = {g: math.log((n + 1) / (c + 1)) + 1 for g, c in df.items()}
        self.vecs = {d: self._norm({g: c * self.idf[g] for g, c in tf.items()}) for d, tf in tfs.items()}

    @staticmethod
    def _norm(v):
        s = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {g: x / s for g, x in v.items()}

    def search(self, query, k=3):
        """[(文書の id, コサイン類似度), ...] を、似ている順に k 個。"""
        q = self._norm({g: c * self.idf.get(g, 0.0) for g, c in Counter(grams(query)).items()})
        scored = [(d, sum(x * self.vecs[d].get(g, 0.0) for g, x in q.items())) for d in self.ids]
        scored.sort(key=lambda x: (-x[1], self.ids.index(x[0])))
        return scored[:k]


def evaluate(search, items, k=3):
    """答えのある質問（doc が null でない）で、recall@1・recall@k・MRR を出す。search(q, k) は [(id, score)]。"""
    xs = [it for it in items if it["doc"]]
    r1 = rk = mrr = 0.0
    for it in xs:
        ids = [d for d, _ in search(it["q"], k)]
        r1 += ids[:1] == [it["doc"]]
        rk += it["doc"] in ids
        mrr += 1 / (ids.index(it["doc"]) + 1) if it["doc"] in ids else 0.0
    n = len(xs)
    return {"n": n, "recall@1": r1 / n, f"recall@{k}": rk / n, "mrr": mrr / n}
