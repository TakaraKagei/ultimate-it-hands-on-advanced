"""A01-DATA-006-H2 のチェック内容。"""

from helpers import TARGET, load

JSONL = TARGET / "fixtures" / "orders_stream.jsonl"


def setup():
    w, s = load("windows"), load("stream")
    ev = w.load(JSONL)
    return w, s, ev, w.batch_totals(ev, 60)


def test_1_小さな流れ():
    s = load("stream")
    e = lambda i, t, a, amt=100: {"event_id": i, "store": 1, "amount": amt, "event_time": t, "arrival_time": a}
    p = s.WindowedTotals(60, delay=10)
    for x in (e("a", 5, 6), e("b", 50, 51), e("c", 65, 66), e("d", 75, 76)):
        p.process(x)
    assert p.watermark == 65 and p.emitted == [(76, 0, 2, 200, "final")]
    p.process(e("b", 50, 77))
    assert p.duplicates == 1
    p.process(e("z", 30, 78))
    assert [x["event_id"] for x in p.late] == ["z"], "閉じた窓への遅れ（受けつけ 0 秒）は捨てる"
    q = s.WindowedTotals(60, delay=10, lateness=30)
    for x in (e("a", 5, 6), e("c", 75, 76), e("z", 30, 78)):
        q.process(x)
    assert q.emitted[-1] == (78, 0, 2, 200, "update") and q.late == []


def test_2_待ち時間と正しさ():
    w, s, ev, truth = setup()
    got = []
    for d in (0, 30, 120, 900):
        p = s.run(ev, 60, d)
        got.append((len(p.late), s.accuracy(p.results(), truth)[0]))
    assert got == [(293, 1), (135, 8), (29, 47), (0, 60)]


def test_3_遅れの受けつけ():
    w, s, ev, truth = setup()
    p = s.run(ev, 60, 30, 900)
    assert p.late == [] and s.accuracy(p.results(), truth) == (60, 60, 0)
    assert sum(1 for x in p.emitted if x[4] == "update") == 135
    assert round(s.first_emit_delay(p, 60), 1) == 34.0
    assert p.max_state == 17 and s.run(ev, 60, 30).max_state == 2, "遅れを受けつけるほど、窓を長く持つ"
    assert p.duplicates == 103


def test_4_待ち時間():
    w, s, ev, truth = setup()
    assert round(s.first_emit_delay(s.run(ev, 60, 0), 60), 1) == 3.8
    assert round(s.first_emit_delay(s.run(ev, 60, 900), 60), 1) == 903.5
