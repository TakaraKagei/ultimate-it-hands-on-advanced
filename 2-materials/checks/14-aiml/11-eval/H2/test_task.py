"""A01-AIML-011-H2 のチェック内容。"""

import tempfile
import time
from pathlib import Path

from helpers import TARGET, load


def test_1_キャッシュのキー():
    m = load("runner")
    k1 = m.Cache.key({"version": "v1", "question": "定休日は？"})
    assert k1 == m.Cache.key({"question": "定休日は？", "version": "v1"}), "キーの順番が違っても、同じ中身なら同じキーに"
    assert k1 != m.Cache.key({"version": "v2", "question": "定休日は？"}), "版が違えば、別のキーに"
    assert isinstance(k1, str) and len(k1) == 64, "sha256 の16進数（64文字）にしよう"


def test_2_ためて読み直す():
    m = load("runner")
    tmp_path = Path(tempfile.mkdtemp())
    c = m.Cache(tmp_path / "cache.json")
    req = {"version": "v1", "question": "定休日は？"}
    assert c.get(req) is None
    c.put(req, "水曜日です")
    assert c.get(req) == "水曜日です"
    c.save()
    assert m.Cache(tmp_path / "cache.json").get(req) == "水曜日です", "save したら、次に開いたときも読めるように"


def test_3_同じ問い合わせは1回だけ():
    m = load("runner")
    tmp_path = Path(tempfile.mkdtemp())
    calls = []
    def fn(req):
        calls.append(req["q"])
        return req["q"] * 2
    c = m.Cache(tmp_path / "c.json")
    f = m.cached(fn, c)
    assert [f({"q": x}) for x in "abab"] == ["aa", "bb", "aa", "bb"]
    assert calls == ["a", "b"], f"同じ問い合わせで、もう一度 fn を呼んでいます：{calls}"
    assert (c.hits, c.misses) == (2, 2)


def test_4_同時に回す():
    m = load("runner")
    def slow(x):
        time.sleep(0.05)
        return x * x
    t = time.perf_counter()
    got = m.run_many(slow, list(range(16)), workers=8)
    took = time.perf_counter() - t
    assert got == [x * x for x in range(16)], "結果は、元の順番のまま返そう"
    assert took < 0.4, f"8個ずつ同時に回せば、0.05秒×16回でも0.2秒くらいのはず：{took:.2f}秒"


def test_5_問い合わせ係で使う():
    m = load("runner")
    tmp_path = Path(tempfile.mkdtemp())
    import sys
    sys.path.insert(0, str(TARGET))
    from app import App
    bot = App(TARGET / "data/docs")
    qs = ["本店の定休日は何曜日ですか？", "配達料はいくらですか？"] * 3
    c = m.Cache(tmp_path / "c.json")
    got = m.run_many(m.cached(lambda r: bot.answer(r["question"]), c), [{"question": q} for q in qs], workers=1)
    assert got == [bot.answer(q) for q in qs] and c.misses == 2
