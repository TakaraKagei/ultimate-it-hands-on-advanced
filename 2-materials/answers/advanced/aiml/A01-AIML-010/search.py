"""資料を分けて、キーワードで探し、当たり具合を測る（A01-AIML-010-H1 の模範解答）。"""

import csv
import math
import unicodedata
from collections import Counter
from pathlib import Path

import numpy as np


def load_docs(folder: str | Path) -> dict[str, str]:
    """フォルダの .md を読み、ファイル名（拡張子なし）→ 本文 の辞書を返す（名前順）。"""
    return {p.stem: p.read_text(encoding="utf-8") for p in sorted(Path(folder).glob("*.md"))}


def load_questions(path: str | Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def chunk(doc_id: str, text: str, size: int = 200, overlap: int = 50) -> list[dict]:
    """text を size 文字ずつ、overlap 文字ずつ重ねて切る。最後の切れ端も入れる。"""
    step = size - overlap
    out, start = [], 0
    while True:
        out.append({"id": f"{doc_id}#{len(out)}", "doc": doc_id, "text": text[start:start + size]})
        if start + size >= len(text):
            return out
        start += step


def bigrams(text: str) -> list[str]:
    """NFKC で正規化して小文字にし、空白を除いてから、隣り合う2文字の組を返す。"""
    s = "".join(unicodedata.normalize("NFKC", text).lower().split())
    return [s[i:i + 2] for i in range(len(s) - 1)]


class BM25:
    def __init__(self, chunks: list[dict], k1: float = 1.5, b: float = 0.75):
        self.chunks, self.k1, self.b = chunks, k1, b
        self.tf = [Counter(bigrams(c["text"])) for c in chunks]
        self.len = np.array([sum(t.values()) for t in self.tf], dtype=float)
        self.avg = self.len.mean()
        df = Counter(g for t in self.tf for g in t)          # 何個の切れ端に出てくるか
        n = len(chunks)
        self.idf = {g: math.log((n - d + 0.5) / (d + 0.5) + 1) for g, d in df.items()}

    def scores(self, query: str) -> np.ndarray:
        out = np.zeros(len(self.chunks))
        norm = self.k1 * (1 - self.b + self.b * self.len / self.avg)
        for g in set(bigrams(query)):
            if g not in self.idf:
                continue
            f = np.array([t.get(g, 0) for t in self.tf], dtype=float)
            out += self.idf[g] * f * (self.k1 + 1) / (f + norm)
        return out

    def search(self, query: str, k: int = 3) -> list[tuple[dict, float]]:
        s = self.scores(query)
        order = np.argsort(-s, kind="stable")[:k]
        return [(self.chunks[i], float(s[i])) for i in order]


def hit(results: list[tuple[dict, float]], question: dict) -> bool:
    """結果のどれかが、正解の資料（doc。| で区切って複数可）の切れ端で、答え（answer）を含んでいれば True。"""
    gold = set(question["doc"].split("|"))
    return any(c["doc"] in gold and question["answer"] in c["text"] for c, _ in results)


def recall_at_k(search, questions: list[dict], k: int) -> float:
    """資料に答えのある質問（type が none でない）のうち、上位 k 件に答えが入っていた割合。"""
    qs = [q for q in questions if q["type"] != "none"]
    return sum(hit(search(q["question"], k), q) for q in qs) / len(qs)
