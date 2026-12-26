"""A01-OPS-002-H2 のチェック内容。"""

from helpers import TARGET, load

FIX = TARGET / "fixtures"


def data():
    t = load("trace")
    sp = t.load(FIX / "spans.jsonl")
    return sp, t.traces(sp)


def test_1_割合で決める():
    s = load("sampling")
    assert s.keep_by_ratio("0" * 16 + "0" * 15 + "1", 0.01) and not s.keep_by_ratio("0" * 16 + "f" * 16, 0.99)
    assert s.keep_by_ratio("f" * 16 + "0" * 16, 0.001), "使うのは下の 64 ビットだけ"
    assert not s.keep_by_ratio("0af7651916cd43dd8448eb211c80319c", 0.0) and s.keep_by_ratio("0af7651916cd43dd8448eb211c80319c", 1.0)
    _, tr = data()
    assert len(s.head_sample(tr, 0.1)) == 56 and len(s.head_sample(tr, 0.01)) == 5


def test_2_始まりで決めると失敗を落とす():
    s = load("sampling")
    _, tr = data()
    h = s.evaluate(s.head_sample(tr, 0.1), tr, 300)
    assert h == {"traces": 56, "spans": 514, "spans_pct": 10.4, "errors": [2, 9], "slow": [3, 32]}
    assert s.evaluate(s.head_sample(tr, 0.01), tr, 300)["errors"] == [0, 9]


def test_3_後で決めると全部残る():
    s = load("sampling")
    _, tr = data()
    t10 = s.evaluate(s.tail_sample(tr, 0.1, 300), tr, 300)
    assert t10 == {"traces": 85, "spans": 918, "spans_pct": 18.5, "errors": [9, 9], "slow": [32, 32]}
    t1 = s.evaluate(s.tail_sample(tr, 0.01, 300), tr, 300)
    assert t1["errors"] == [9, 9] and t1["spans_pct"] == 10.0
    assert s.head_sample(tr, 0.1) <= s.tail_sample(tr, 0.1, 300), "同じ割合なら、先に決めた分は全部ふくむ"


def test_4_待つ間は持っていないといけない():
    s = load("sampling")
    sp, _ = data()
    assert [s.buffer_needed(sp, w) for w in (0, 1000, 2000)] == [84, 885, 1362]
