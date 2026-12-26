"""A01-AIML-010-H1 のチェック内容。"""

import math
from collections import Counter

import numpy as np

from helpers import TARGET, load


def test_1_読み込み():
    m = load("search")
    docs = m.load_docs(TARGET / "data/docs")
    assert len(docs) == 24 and list(docs)[0] == "01-hours", "data/docs の24個の .md を、名前順に読もう（キーは拡張子なし）"
    qs = m.load_questions(TARGET / "data/questions.tsv")
    assert len(qs) == 30 and qs[0]["id"] == "q01" and qs[0]["answer"] == "1年間"


def test_2_切り分け():
    m = load("search")
    got = m.chunk("d", "abcdefghij", 4, 1)
    assert [c["text"] for c in got] == ["abcd", "defg", "ghij"], f"4文字ずつ、1文字重ねて切ろう：{[c['text'] for c in got]}"
    assert [c["id"] for c in got] == ["d#0", "d#1", "d#2"] and all(c["doc"] == "d" for c in got)
    got = m.chunk("d", "abcdefghijk", 4, 1)
    assert got[-1]["text"] == "jk", "最後の切れ端も入れよう（資料の最後の答えが探せなくなる）"
    assert [c["text"] for c in m.chunk("d", "abc", 10, 2)] == ["abc"]


def test_3_文字の組():
    m = load("search")
    assert m.bigrams("Ｗｉ－Ｆｉ の 案内") == ["wi", "i-", "-f", "fi", "iの", "の案", "案内"], \
        "NFKC で正規化し、小文字にして、空白を除いてから2文字ずつ"


def reference_scores(texts, query, bigrams, k1=1.5, b=0.75):
    tf = [Counter(bigrams(t)) for t in texts]
    lens = np.array([sum(t.values()) for t in tf], dtype=float)
    df = Counter(g for t in tf for g in t)
    n = len(texts)
    out = np.zeros(n)
    for g in set(bigrams(query)):
        if g not in df:
            continue
        idf = math.log((n - df[g] + 0.5) / (df[g] + 0.5) + 1)
        for i, t in enumerate(tf):
            f = t.get(g, 0)
            out[i] += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * lens[i] / lens.mean()))
    return out


def test_4_BM25():
    m = load("search")
    texts = ["ねこがすきです", "いぬがすきです", "ねこねこねこねこ", "とりもすき"]
    chunks = [{"id": f"t#{i}", "doc": "t", "text": t} for i, t in enumerate(texts)]
    bm = m.BM25(chunks)
    want = reference_scores(texts, "ねこがすき", m.bigrams)
    assert np.allclose(bm.scores("ねこがすき"), want), \
        "BM25 の点数が式と合いません（df は「その組が出てくる切れ端の数」。長さで割る調整は？）"
    res = bm.search("ねこがすき", 2)
    assert [c["id"] for c, _ in res] == ["t#0", "t#2"] and res[0][1] >= res[1][1]


def test_5_評価():
    m = load("search")
    docs = m.load_docs(TARGET / "data/docs")
    qs = m.load_questions(TARGET / "data/questions.tsv")
    chunks = [c for d, t in docs.items() for c in m.chunk(d, t, 200, 50)]
    bm = m.BM25(chunks)
    res = bm.search("本店の定休日は何曜日ですか？", 3)
    assert res[0][0]["doc"] == "01-hours"
    q = {"doc": "04-allergy|05-drinks", "answer": "豆乳", "type": "para"}
    fake = [({"doc": "05-drinks", "text": "豆乳に変更できます"}, 1.0)]
    assert m.hit(fake, q) and not m.hit([({"doc": "06-food", "text": "豆乳"}, 1.0)], q)
    r = m.recall_at_k(bm.search, qs, 3)
    assert 0.74 <= r <= 0.82, f"BM25 の recall@3 は約0.78になるはずです：{r:.3f}（none の質問は数えない）"
