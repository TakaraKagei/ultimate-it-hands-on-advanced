"""A01-ARCH-004-H2 のチェック内容。"""

import sys
import tempfile
from pathlib import Path

from helpers import TARGET, load


class Crash(BaseException):
    pass


def _world():
    return {"made": set(), "undone": []}


def _steps(w, sid, crash_after=None):
    s = load("saga")

    def act(name):
        def run(attempt):
            w["made"].add((sid, name))
            if name == crash_after:
                raise Crash()
        return run

    def undo(name):
        def run(attempt):
            w["undone"].append((sid, name))
            w["made"].discard((sid, name))
        return run
    return [s.step(n, act(n), undo(n)) for n in ("A", "B", "C")]


def test_1_追記と読み込み():
    sl = load("saga_log")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "saga.log"
        sl.SagaLog(p, "s1").append({"event": "start", "step": "A"})
        sl.SagaLog(p, "s2").append({"event": "end", "step": None})
        with p.open("a") as f:
            f.write('{"saga": "s1", "ev')          # 書きかけで落ちた行
        got = sl.read(p)
        assert list(got) == ["s1", "s2"] and got["s1"][0]["event"] == "start"
        assert sl.unfinished(p) == ["s1"]
        assert sl.read(Path(d) / "none.log") == {}


def test_2_落ちたら立て直す():
    s, sl = load("saga"), load("saga_log")
    w = _world()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "saga.log"
        try:
            s.run_saga(_steps(w, "s1", crash_after="B"), log=sl.SagaLog(p, "s1"))
        except Crash:
            pass
        assert ("s1", "B") in w["made"]
        res = sl.recover(p, lambda sid: _steps(w, sid))
        assert res == {"s1": []} and w["made"] == set()
        assert w["undone"] == [("s1", "B"), ("s1", "A")], "始めた手順を、逆順に取り消す"
        assert sl.unfinished(p) == []


def test_3_終わったものは触らない():
    s, sl = load("saga"), load("saga_log")
    w = _world()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "saga.log"
        s.run_saga(_steps(w, "ok"), log=sl.SagaLog(p, "ok"))
        assert sl.recover(p, lambda sid: _steps(w, sid)) == {}
        assert len(w["made"]) == 3 and w["undone"] == []


def test_4_取り消しの途中で落ちた():
    s, sl = load("saga"), load("saga_log")
    w = _world()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "saga.log"
        log = sl.SagaLog(p, "s3")
        for e in (("start", "A"), ("done", "A"), ("start", "B"), ("done", "B"), ("start", "C"), ("failed", "C"),
                  ("compensate", "B"), ("compensated", "B")):
            log.append({"event": e[0], "step": e[1]})
        w["made"] |= {("s3", "A")}
        sl.recover(p, lambda sid: _steps(w, sid))
        assert ("s3", "B") not in w["undone"], "取り消し済みの B は、もう一度取り消さない"
        assert ("s3", "A") in w["undone"] and ("s3", "C") in w["undone"]


def test_5_練習用の世界で():
    s, sl = load("saga"), load("saga_log")
    sys.path.insert(0, str(TARGET / "tools"))
    from services import World
    w = World(seed=3, decline=0, out_of_stock=0, delivery_fail=0, pay_timeout=0, refund_flaky=0)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "saga.log"

        def steps(sid, crash=False):
            o = int(sid)

            def charge(a):
                w.charge(o, 680, f"{o}:c")
                if crash:
                    raise Crash()
            return [s.step("在庫", lambda a: w.reserve(o), lambda a: w.release(o)),
                    s.step("決済", charge, lambda a: w.refund(o))]
        try:
            s.run_saga(steps(1, crash=True), log=sl.SagaLog(p, 1))
        except Crash:
            pass
        assert sum(w.ledger[1]) == 680
        sl.recover(p, lambda sid: steps(sid))
        assert w.check(1, 680), "立て直したあと、お金も在庫も残らない"
