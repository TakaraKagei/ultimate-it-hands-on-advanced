"""文を作って、「らしさ」と「多様さ」を測る（A01-AIML-009-H2 の模範解答）。

モデルは next_logits(ids) → 次のトークンの logits（1次元の配列）を返す関数として受け取る。
14章08の GPT でも、ほかのどんなモデルでも使える。
"""

import numpy as np

import sampling


def generate(next_logits, ids: list[int], n: int, rng: np.random.Generator, **options) -> list[int]:
    """ids の続きを n トークン作り、合わせたリストを返す。options は sampling.choose に渡す。"""
    ids = list(ids)
    for _ in range(n):
        ids.append(sampling.choose(next_logits(ids), rng, **options))
    return ids


def ngrams(seq: list[int], n: int) -> list[tuple]:
    return [tuple(seq[i:i + n]) for i in range(len(seq) - n + 1)]


def distinct_n(seqs: list[list[int]], n: int = 2) -> float:
    """すべての列の n-gram のうち、種類の数の割合（多様さ）。n-gram がなければ0。"""
    grams = [g for s in seqs for g in ngrams(s, n)]
    return len(set(grams)) / len(grams) if grams else 0.0


def repeat_rate(seq: list[int], n: int = 4) -> float:
    """列の n-gram のうち、同じ列の前のほうに、すでに出てきたものの割合（くり返し）。"""
    seen, rep, grams = set(), 0, ngrams(seq, n)
    for g in grams:
        rep += g in seen
        seen.add(g)
    return rep / len(grams) if grams else 0.0


def avg_logprob(next_logits, ids: list[int], start: int) -> float:
    """ids[start:] の各トークンに、モデルが（温度1で）付けた確率の log の平均（らしさ）。"""
    total = 0.0
    for t in range(start, len(ids)):
        z = np.asarray(next_logits(ids[:t]), dtype=np.float64)
        z = z - z.max()
        total += z[ids[t]] - np.log(np.exp(z).sum())
    return total / (len(ids) - start)
