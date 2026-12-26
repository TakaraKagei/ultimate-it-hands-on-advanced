"""A01-OPS-005-H1 のチェック内容。"""

from helpers import TARGET, load

FIX = TARGET / "fixtures"


def data():
    c = load("chaos")
    return c, c.load(FIX / "client.jsonl"), c.load(FIX / "frontend.jsonl")


def test_1_時期と良いリクエスト():
    c, _, _ = data()
    assert [c.phase(t) for t in (0, 7999.9, 8000, 15999, 16000)] == ["before", "before", "fault", "fault", "after"]
    assert c.good({"code": 200, "ms": 300}) and not c.good({"code": 200, "ms": 300.1}) and not c.good({"code": 502, "ms": 5})


def test_2_まとめる():
    c, cl, _ = data()
    s = c.summarize(cl)
    assert s[("naive", "slow_b", "fault")] == {"n": 320, "ok": 320, "degraded": 0, "good": 214, "good_rate": 0.6687, "p99": 859.3}, "全部成功でも、遅ければ良くない"
    assert s[("resilient", "recs_down", "fault")]["degraded"] == 320 and s[("naive", "recs_down", "fault")]["ok"] == 0
    assert s[("resilient", "slow_b", "fault")]["good"] == 316


def test_3_仮説を判定する():
    c, cl, _ = data()
    h = c.hypothesis(c.summarize(cl))
    assert not any(v for (cfg, _), v in h.items() if cfg == "naive")
    assert h[("resilient", "kill_b")] and h[("resilient", "error_b")] and h[("resilient", "recs_down")]
    assert not h[("resilient", "slow_b")], "守りを入れても、遅くする実験で仮説が崩れた"


def test_4_影響の広さと呼ぶ回数():
    c, cl, fr = data()
    assert c.blast_radius(cl, "naive", "recs_down") == 1.0 and c.blast_radius(cl, "naive", "kill_b") == 0.3312
    assert c.blast_radius(cl, "resilient", "slow_b") == 0.0125
    assert c.calls_per_page(fr, "naive", "kill_b") == 1.0 and c.calls_per_page(fr, "resilient", "slow_b") == 1.0094
