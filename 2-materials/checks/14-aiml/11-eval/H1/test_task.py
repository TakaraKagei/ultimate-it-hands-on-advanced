"""A01-AIML-011-H1 のチェック内容。"""

import numpy as np

from helpers import TARGET, load

ITEM = {"id": "x", "type": "same", "question": "定休日は？", "doc": "01-hours", "answer": "水曜日"}
NONE = {"id": "y", "type": "none", "question": "お酒は？", "doc": "-", "answer": "-"}


def test_1_読み込みと出典():
    m = load("evaluate")
    items = m.load_items(TARGET / "data/test.tsv")
    assert len(items) == 40 and items[0]["id"] == "t01"
    assert m.citations("水曜日です。 [01-hours#0] と [02-reservation#1]") == ["01-hours#0", "02-reservation#1"]
    assert m.citations("出典なし") == []


def test_2_採点():
    m = load("evaluate")
    assert m.grade("定休日は水曜日です。 [01-hours#0]", ITEM)["correct"] is True
    g = m.grade("定休日は水曜日です。 [23-quality#0]", ITEM)
    assert g["correct"] is False and g["cited"] is False, "答えの文字があっても、出典が正解の資料でなければ不正解"
    assert m.grade("定休日はありません。 [01-hours#0]", ITEM)["correct"] is False
    multi = dict(ITEM, doc="04-allergy|05-drinks", answer="豆乳")
    assert m.grade("豆乳に変えられます [05-drinks#1]", multi)["correct"] is True, "正解の資料は | で区切って複数あることがある"
    assert m.grade("資料には書かれていません。", NONE)["correct"] is True
    assert m.grade("置いていません。 [05-drinks#0]", NONE)["correct"] is False, "答えのない質問は「資料には書かれていません」と答えたら正解"
    assert m.grade("資料には書かれていません。", ITEM)["refused"] is True


def test_3_全部に答えさせる():
    m = load("evaluate")
    items = [ITEM, NONE]
    recs = m.run(lambda q: "水曜日です [01-hours#0]" if "定休日" in q else "資料には書かれていません。", items)
    assert [r["id"] for r in recs] == ["x", "y"] and all(r["correct"] for r in recs)
    assert recs[0]["answer"] == "水曜日です [01-hours#0]", "記録に、答えそのものも残そう（あとで人が読むため）"
    recs = m.run(lambda q: "わかりません", items)
    assert m.accuracy(recs) == 0
    recs = m.run(lambda q: "資料には書かれていません。", items)
    assert m.accuracy(recs) == 0.5 and m.accuracy(recs, "none") == 1.0, "断った答えも、分母に入れて数えよう"


def test_4_範囲():
    m = load("evaluate")
    assert m.bootstrap_ci([1] * 30) == (1.0, 1.0)
    v = [1] * 15 + [0] * 15
    lo, hi = m.bootstrap_ci(v, seed=0)
    assert lo < 0.5 < hi and 0.25 < hi - lo < 0.45, f"30問・正解率0.5なら、幅は0.35くらいのはず：{lo:.3f}〜{hi:.3f}（戻して引き直している？）"
    assert m.bootstrap_ci(v, seed=0) == (lo, hi), "seed が同じなら、同じ結果にしよう"
    lo2, hi2 = m.bootstrap_ci([1] * 150 + [0] * 150)
    assert hi2 - lo2 < (hi - lo) / 2, "質問を10倍にすると、幅は約3分の1になるはず"


def test_5_比べる():
    m = load("evaluate")
    a = [{"id": str(i), "correct": c} for i, c in enumerate([1, 1, 0, 0, 1, 0])]
    b = [{"id": str(i), "correct": c} for i, c in reversed(list(enumerate([1, 0, 1, 1, 1, 0])))]
    got = m.compare(a, b)
    assert (got["better"], got["worse"], got["same"]) == (2, 1, 3), "同じ id どうしで比べよう（並び順が違っても）"
    assert abs(got["diff"] - 1 / 6) < 1e-9 and got["ci"][0] <= got["diff"] <= got["ci"][1]


def test_6_問い合わせ係を測る():
    m = load("evaluate")
    import sys
    sys.path.insert(0, str(TARGET))
    from app import App
    recs = m.run(App(TARGET / "data/docs").answer, m.load_items(TARGET / "data/dev.tsv"))
    assert abs(m.accuracy(recs) - 14 / 30) < 1e-9, f"版1の dev の正解率は 14/30 のはずです：{m.accuracy(recs):.3f}"
