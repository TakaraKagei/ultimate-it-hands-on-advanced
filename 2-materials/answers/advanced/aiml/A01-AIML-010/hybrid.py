"""意味のベクトルで探し、キーワード検索と組み合わせ、AIへの指示を作る（A01-AIML-010-H2 の模範解答）。"""

import math
from collections import Counter

import numpy as np

from search import bigrams


class LSA:
    """TF-IDF の表を特異値分解して、dim 次元の「意味のベクトル」で探す。"""

    def __init__(self, chunks: list[dict], dim: int = 64):
        self.chunks = chunks
        tfs = [Counter(bigrams(c["text"])) for c in chunks]
        vocab = sorted({g for t in tfs for g in t})
        self.index = {g: i for i, g in enumerate(vocab)}
        df = Counter(g for t in tfs for g in t)
        n = len(chunks)
        self.idf = np.array([math.log(n / df[g]) + 1 for g in vocab])
        X = np.array([self._tfidf(t) for t in tfs])
        U, S, Vt = np.linalg.svd(X, full_matrices=False)
        self.dim = min(dim, len(S))
        self.V = Vt[: self.dim].T                       # (語彙, dim)
        self.E = self._normalize(X @ self.V)            # 切れ端のベクトル

    def _tfidf(self, tf: Counter) -> np.ndarray:
        v = np.zeros(len(self.index))
        for g, c in tf.items():
            if g in self.index:
                v[self.index[g]] = c
        v = v * self.idf
        n = np.linalg.norm(v)
        return v / n if n else v

    @staticmethod
    def _normalize(M: np.ndarray) -> np.ndarray:
        n = np.linalg.norm(M, axis=-1, keepdims=True)
        return np.divide(M, n, out=np.zeros_like(M), where=n > 0)

    def embed(self, text: str) -> np.ndarray:
        return self._normalize(self._tfidf(Counter(bigrams(text))) @ self.V)

    def search(self, query: str, k: int = 3) -> list[tuple[dict, float]]:
        s = self.E @ self.embed(query)
        order = np.argsort(-s, kind="stable")[:k]
        return [(self.chunks[i], float(s[i])) for i in order]


def rrf(rankings: list[list[str]], k: int = 60) -> list[str]:
    """順位の逆数で混ぜる（Reciprocal Rank Fusion）。各 id の点数は Σ 1/(k + 順位)。順位は1から。"""
    score: dict[str, float] = {}
    for ranking in rankings:
        for r, cid in enumerate(ranking, start=1):
            score[cid] = score.get(cid, 0.0) + 1 / (k + r)
    return sorted(score, key=lambda c: (-score[c], c))


class Hybrid:
    """2つの検索の上位 depth 件を、rrf で混ぜる。"""

    def __init__(self, searchers: list, depth: int = 20, k: int = 60):
        self.searchers, self.depth, self.k = searchers, depth, k

    def search(self, query: str, k: int = 3) -> list[tuple[dict, float]]:
        by_id = {}
        rankings = []
        for s in self.searchers:
            res = s.search(query, self.depth)
            rankings.append([c["id"] for c, _ in res])
            by_id.update({c["id"]: c for c, _ in res})
        fused = rrf(rankings, self.k)[:k]
        return [(by_id[cid], 0.0) for cid in fused]


def build_prompt(question: str, results: list[tuple[dict, float]]) -> str:
    """見つけた切れ端を [id] つきで並べ、資料だけで答えるように指示する文を作る。"""
    lines = ["次の資料だけを使って、質問に答えてください。",
             "答えには、使った資料の [id] を書いてください。",
             "資料に答えがないときは「資料には書かれていません」と答えてください。", "", "# 資料"]
    for c, _ in results:
        lines.append(f"[{c['id']}] {c['text'].strip()}")
    lines += ["", "# 質問", question]
    return "\n".join(lines)
