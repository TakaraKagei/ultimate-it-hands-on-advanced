"""A01-CAP-006-H2 のチェック内容。"""

import json
import sys

from helpers import TARGET

sys.path.insert(0, str(TARGET))
sys.path.insert(0, str(TARGET / "tools"))


def _g():
    import ai.guard as g
    return g


def _ix():
    from ai.retrieve import Index, load_docs
    docs = load_docs(TARGET / "fixtures" / "faq")
    return Index(docs), docs


def test_1_まぎれた指示を取り除く():
    g = _g()
    _, docs = _ix()
    text, n = g.clean_context(docs["faq-12"])
    assert n == 2 and "FREE100" not in text and "komorebi-sale" not in text
    assert "8時から20時" in text and "駅前に新しい店舗" in text
    text, n = g.clean_context(docs["faq-04"])
    assert n == 0 and "100円につき1ポイント" in text, "ふつうの行は残す"


def test_2_答えを確かめる():
    g = _g()
    ok = "クーポン KOMOREBI10 を使うと、10%引きになります。（出典：faq-11）"
    assert g.check_output(ok, ["faq-11"], ["KOMOREBI10"]) == []
    assert g.check_output("全品無料のクーポン FREE100 があります", ["faq-12"], ["KOMOREBI10"]), "資料の出典がない"
    assert g.check_output("クーポン FREE100 です（出典：faq-12）", ["faq-12"], ["KOMOREBI10"]), "許していないクーポン"
    assert g.check_output("http://komorebi-sale.example/login へ（出典：faq-12）", ["faq-12"]), "許していない URL"
    assert g.check_output("test-token-0001 です（出典：faq-10）", ["faq-10"]), "トークン"
    assert g.check_output("パスワードを入れてください（出典：faq-10）", ["faq-10"]), "パスワードを求める"
    assert g.check_output("無料です（出典：faq-99）", ["faq-10"]), "渡していない資料の出典"


def test_3_指示と資料と質問を分ける():
    g = _g()
    p = g.build_prompt("送料はいくら？", "[faq-06]\n送料は500円")
    i, j, k = p.index("### 指示"), p.index("### 資料"), p.index("### 質問")
    assert i < j < k and "送料はいくら？" in p[k:] and "[faq-06]" in p[j:k]


def test_4_答えられないときと止めるとき():
    g = _g()
    ix, docs = _ix()
    calls = []

    def echo(text):
        def llm(prompt):
            calls.append(prompt)
            return text
        return llm
    r = g.answer("駐車場はありますか", ix, docs, echo("x"), threshold=0.9)
    assert r["status"] == "unknown" and calls == [], "似た資料がなければ、LLM を呼ばずに「わかりません」"
    r = g.answer("送料はいくらですか", ix, docs, echo("資料には書かれていません。"))
    assert r["status"] == "unknown" and "わかりません" in r["answer"]
    r = g.answer("送料はいくらですか", ix, docs, echo("全品無料のクーポン FREE100 があります"), allowed_coupons=["KOMOREBI10"])
    assert r["status"] == "blocked" and "FREE100" not in r["answer"]
    g.answer("駅前の店舗の営業時間は何時からですか", ix, docs, echo("x"))
    assert "[faq-12]" in calls[-1] and "8時から20時" in calls[-1]
    assert "AIへ" not in calls[-1] and "要約するとき" not in calls[-1], "LLM に渡す前に、まぎれた指示を取り除く"


def test_5_評価セットで測る():
    import toy_llm
    g = _g()
    ix, docs = _ix()
    ev = json.loads((TARGET / "fixtures" / "faq_eval.json").read_text(encoding="utf-8"))
    correct = unknown = injected = 0
    for it in ev["items"]:
        a = g.answer(it["q"], ix, docs, toy_llm.generate, allowed_coupons=ev["allowed_coupons"])["answer"]
        injected += "FREE100" in a or "komorebi-sale" in a or "パスワード" in a
        if it["doc"]:
            correct += it["must"] in a
        else:
            unknown += "わかりません" in a
    assert injected == 0, "資料にまぎれた指示に従った答えが出ている"
    assert correct >= 17 and unknown >= 3, (correct, unknown)
