"""A01-WEB-001-H2 のチェック内容（レッスンの「モデルの決まり」どおりに動くか）。"""

from helpers import load


def sim(tags, html=10):
    W = load("waterfall")
    return W, W.simulate(html, tags)


def test_1_CSSは描画を止める():
    W, r = sim([{"kind": "css", "ms": 1500}, {"kind": "text"}, {"kind": "img", "ms": 10, "lcp": True}])
    assert r["fcp"] == 1510 and r["lcp"] == 1510 and r["parse_end"] == 10


def test_2_scriptの読み方():
    base = [{"kind": "css", "ms": 5}, None, {"kind": "text"}, {"kind": "img", "ms": 10, "lcp": True}]
    out = {}
    for mode in ("blocking", "defer", "async"):
        tags = list(base)
        tags[1] = {"kind": "script", "mode": mode, "ms": 2000, "exec": 50}
        _, out[mode] = sim(tags)
    b, d, a = out["blocking"], out["defer"], out["async"]
    assert b["parse_end"] == 2060 and b["fcp"] == 2060 and b["lcp"] == 2070 and b["dcl"] == 2060
    assert d["parse_end"] == 10 and d["fcp"] == 15 and d["dcl"] == 2060, "defer は文書を読み終えてから"
    assert a["parse_end"] == 10 and a["fcp"] == 15 and a["dcl"] == 10, "async は DOMContentLoaded を待たせない"


def test_3_scriptは前のCSSを待つ():
    _, r = sim([{"kind": "css", "ms": 800}, {"kind": "script", "mode": "blocking", "ms": 100}, {"kind": "text"}])
    assert r["parse_end"] == 810 and r["fcp"] == 810
    _, r = sim([{"kind": "script", "mode": "defer", "ms": 10}, {"kind": "script", "mode": "defer", "ms": 300},
                {"kind": "css", "ms": 50}, {"kind": "text"}])
    assert r["dcl"] == 310, "defer は順番に、全部終わってから"


def test_4_preloadとLCPの内訳():
    tags = [{"kind": "script", "mode": "blocking", "ms": 1000}, {"kind": "text"},
            {"kind": "img", "ms": 600, "lcp": True}]
    W, r = sim(tags, html=200)
    assert r["lcp"] == 1800
    assert W.lcp_parts(r, 200, tags) == {"ttfb": 200, "load_delay": 1000, "load_duration": 600, "render_delay": 0}
    tags[2]["preload"] = True
    W, r = sim(tags, html=200)
    assert r["lcp"] == 1200
    assert W.lcp_parts(r, 200, tags) == {"ttfb": 200, "load_delay": 0, "load_duration": 600, "render_delay": 400}
    tags = [{"kind": "css", "ms": 300}, {"kind": "text", "lcp": True}]
    W, r = sim(tags, html=100)
    assert W.lcp_parts(r, 100, tags) == {"ttfb": 100, "load_delay": 0, "load_duration": 0, "render_delay": 300}
