"""A01-ARCH-004-H1 のチェック内容。"""

from helpers import load


def _rec(trace, name, fail_times=0, exc=ValueError, comp_fail=0):
    state = {"a": 0, "c": 0}

    def action(attempt):
        state["a"] += 1
        trace.append(f"{name}:{attempt}")
        if state["a"] <= fail_times:
            raise exc(name)

    def comp(attempt):
        state["c"] += 1
        trace.append(f"undo {name}")
        if state["c"] <= comp_fail:
            raise ConnectionError(name)
    return action, comp


def test_1_全部成功():
    s = load("saga")
    t = []
    steps = [s.step(n, *_rec(t, n)) for n in "ABC"]
    r = s.run_saga(steps)
    assert r["status"] == "done" and r["done"] == ["A", "B", "C"] and t == ["A:0", "B:0", "C:0"]


def test_2_逆順に取り消す():
    s = load("saga")
    t = []
    steps = [s.step("A", *_rec(t, "A")), s.step("B", *_rec(t, "B")), s.step("C", *_rec(t, "C", fail_times=1))]
    r = s.run_saga(steps)
    assert r["status"] == "compensated" and r["failed"] == "C"
    assert t == ["A:0", "B:0", "C:0", "undo B", "undo A"], t


def test_3_再試行は_retryable_だけ():
    s = load("saga")
    t = []
    r = s.run_saga([s.step("A", *_rec(t, "A", fail_times=2, exc=TimeoutError))], retries=3)
    assert r["status"] == "done" and t == ["A:0", "A:1", "A:2"]
    t2 = []
    r = s.run_saga([s.step("A", *_rec(t2, "A", fail_times=2, exc=ValueError))], retries=3)
    assert r["status"] == "compensated" and t2 == ["A:0"], "ValueError は再試行しない"


def test_4_取り消せないと_stuck():
    s = load("saga")
    t = []
    a = s.step("A", *_rec(t, "A", comp_fail=10))
    b = s.step("B", *_rec(t, "B", fail_times=1))
    r = s.run_saga([a, b], comp_retries=3)
    assert r["status"] == "stuck" and r["stuck"] == ["A"] and t.count("undo A") == 3
    t2 = []
    a = s.step("A", *_rec(t2, "A", comp_fail=2))
    r = s.run_saga([a, s.step("B", *_rec(t2, "B", fail_times=1))], comp_retries=3)
    assert r["status"] == "compensated"


def test_5_記録():
    s = load("saga")
    t, log = [], []
    s.run_saga([s.step("A", *_rec(t, "A")), s.step("B", *_rec(t, "B", fail_times=1)), s.step("C", *_rec(t, "C"))], log=log)
    ev = [(e["event"], e["step"]) for e in log]
    assert ev[:4] == [("start", "A"), ("done", "A"), ("start", "B"), ("failed", "B")]
    assert ("compensate", "A") in ev and ("compensated", "A") in ev and log[-1]["event"] == "end"
    assert log[-1]["status"] == "compensated"
