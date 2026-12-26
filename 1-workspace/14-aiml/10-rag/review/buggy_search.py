"""後輩の山田さんが書いた、資料の切り分けと BM25（A01-AIML-010-R1 で調べる対象）。

「問い合わせ係が、資料に書いてあるはずのことを、ときどき『書かれていません』と言う。
特に、資料の最後のほうに書いてあることが見つからない気がする」とのこと。
"""

import math
import unicodedata
from collections import Counter

import numpy as np


def chunk(doc_id, text, size=200, overlap=50):
    step = size - overlap
    out, start = [], 0
    while start + size <= len(text):
        out.append({"id": f"{doc_id}#{len(out)}", "doc": doc_id, "text": text[start:start + size]})
        start += step
    if not out:
        out.append({"id": f"{doc_id}#0", "doc": doc_id, "text": text})
    return out


def bigrams(text):
    s = "".join(unicodedata.normalize("NFKC", text).lower().split())
    return [s[i:i + 2] for i in range(len(s) - 1)]


class BM25:
    def __init__(self, chunks, k1=1.5, b=0.75):
        self.chunks, self.k1, self.b = chunks, k1, b
        self.tf = [Counter(bigrams(c["text"])) for c in chunks]
        self.len = np.array([sum(t.values()) for t in self.tf], dtype=float)
        self.avg = self.len.mean()
        df = Counter(g for t in self.tf for g in t.elements())
        n = len(chunks)
        self.idf = {g: math.log((n - d + 0.5) / (d + 0.5) + 1) for g, d in df.items()}

    def scores(self, query):
        out = np.zeros(len(self.chunks))
        norm = self.k1 * (1 - self.b + self.b * self.len / self.avg)
        for g in set(bigrams(query)):
            if g not in self.idf:
                continue
            f = np.array([t.get(g, 0) for t in self.tf], dtype=float)
            out += self.idf[g] * f * (self.k1 + 1) / (f + norm)
        return out

    def search(self, query, k=3):
        s = self.scores(query)
        order = np.argsort(-s, kind="stable")[:k]
        return [(self.chunks[i], float(s[i])) for i in order]
