"""A01-CAP-006-H1 のチェック内容。"""

import json
import sys

from helpers import TARGET

sys.path.insert(0, str(TARGET))


def _m():
    import ai.retrieve as m
    return m


def test_1_文字のかたまり():
    m = _m()
    assert m.grams("ＡＢ c。") == ["ab", "bc"], "NFKC でそろえ、小文字にし、空白と記号を除く"
    assert m.grams("豆") == [] and m.grams("") == []
    assert m.grams("送料は？") == ["送料", "料は"]


def test_2_似ている順():
    m = _m()
    docs = {"a": "コーヒー豆の保存", "b": "コーヒー牛乳の作り方", "c": "紅茶の茶葉"}
    ix = m.Index(docs)
    r = ix.search("コーヒー豆の保存", k=3)
    assert [d for d, _ in r][0] == "a" and len(r) == 3
    assert abs(r[0][1] - 1.0) < 1e-9, "同じ文ならコサイン類似度は 1"
    assert all(r[i][1] >= r[i + 1][1] for i in range(2))
    assert ix.search("牛乳", k=1)[0][0] == "b"


def test_3_どこにでもある言葉は軽く():
    m = _m()
    ix = m.Index({"a": "コーヒーの豆", "b": "コーヒーの牛乳", "c": "コーヒーの砂糖"})
    assert ix.idf["コー"] < ix.idf["牛乳"], "すべての文書にあるかたまりは、idf が小さい"
    assert ix.search("コーヒーの砂糖", 1)[0][0] == "c"


def test_4_評価():
    m = _m()
    items = [{"q": "x", "doc": "a"}, {"q": "y", "doc": "b"}, {"q": "z", "doc": "c"}, {"q": "w", "doc": None}]
    fake = {"x": ["a", "b", "c"], "y": ["a", "b", "c"], "z": ["a", "b", "d"]}
    r = m.evaluate(lambda q, k: [(d, 1.0) for d in fake[q][:k]], items, k=3)
    assert r["n"] == 3
    assert abs(r["recall@1"] - 1 / 3) < 1e-9 and abs(r["recall@3"] - 2 / 3) < 1e-9
    assert abs(r["mrr"] - (1 + 0.5 + 0) / 3) < 1e-9


def test_5_よくある質問で測る():
    m = _m()
    docs = m.load_docs(TARGET / "fixtures" / "faq")
    assert len(docs) == 12 and "faq-01" in docs
    items = json.loads((TARGET / "fixtures" / "faq_eval.json").read_text(encoding="utf-8"))["items"]
    r = m.evaluate(m.Index(docs).search, items, k=3)
    assert r["recall@3"] >= 0.95 and r["recall@1"] >= 0.9, r
