"""A01-AIML-010-H2 のチェック内容。"""

import numpy as np

from helpers import TARGET, load


def real_chunks():
    s = load("search")
    docs = s.load_docs(TARGET / "data/docs")
    return s, [c for d, t in docs.items() for c in s.chunk(d, t, 200, 50)], s.load_questions(TARGET / "data/questions.tsv")


def test_1_意味のベクトル():
    m = load("hybrid")
    s, chunks, qs = real_chunks()
    lsa = m.LSA(chunks, dim=16)
    assert lsa.E.shape == (len(chunks), 16), "切れ端のベクトル E は (切れ端の数, dim) のはずです"
    assert np.allclose(np.linalg.norm(lsa.E, axis=1), 1), "ベクトルは長さ1にそろえよう"
    res = lsa.search(chunks[10]["text"], 3)
    assert res[0][0]["id"] == chunks[10]["id"], "切れ端そのものを質問にしたら、その切れ端がいちばん上に来るはずです"
    assert m.LSA(chunks[:5], dim=64).E.shape[1] <= 5, "dim は、特異値の数より大きくできない"
    r = s.recall_at_k(m.LSA(chunks, dim=64).search, qs, 3)
    assert r >= 0.7, f"LSA（64次元）の recall@3 は0.7以上になるはずです：{r:.3f}"


def test_2_順位で混ぜる():
    m = load("hybrid")
    got = m.rrf([["a", "b", "c"], ["b", "c", "d"]], k=60)
    assert got == ["b", "c", "a", "d"], f"点数は Σ 1/(60＋順位)。b＞c＞a＞d のはずです：{got}"


def test_3_組み合わせる():
    m = load("hybrid")
    s, chunks, qs = real_chunks()
    h = m.Hybrid([s.BM25(chunks), m.LSA(chunks, 64)], depth=20)
    res = h.search("KB-204 はどんな味ですか？", 3)
    assert len(res) == 3 and res[0][0]["doc"] == "19-beans"
    assert len({c["id"] for c, _ in res}) == 3, "同じ切れ端を2回入れないように"


def test_4_指示文():
    m = load("hybrid")
    res = [({"id": "01-hours#0", "doc": "01-hours", "text": "定休日は水曜日です。"}, 1.0)]
    p = m.build_prompt("定休日は？", res)
    assert "[01-hours#0]" in p and "定休日は水曜日です。" in p and "定休日は？" in p
    assert "資料には書かれていません" in p, "答えがないときの答え方も、指示に入れよう"
