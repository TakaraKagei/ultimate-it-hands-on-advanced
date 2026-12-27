"""A01-ARCH-006-H2 のチェック内容（シミュレーターでは、H1 で作った vote.py も使う）。"""

import random
import sys

from helpers import TARGET, load


def L(*terms):
    return [{"term": t, "cmd": f"c{i + 1}"} for i, t in enumerate(terms)]


def test_1_続けて書く():
    r = load("replicate")
    ok, new = r.on_append_entries(L(1, 1), 2, 1, [{"term": 2, "cmd": "x"}])
    assert ok and [e["term"] for e in new] == [1, 1, 2]
    ok, new = r.on_append_entries([], 0, 0, L(1, 1))
    assert ok and len(new) == 2


def test_2_合わなければ断る():
    r = load("replicate")
    log = L(1, 1)
    assert r.on_append_entries(log, 3, 1, [])[0] is False, "持っていない番号の続きは書けない"
    assert r.on_append_entries(log, 2, 2, [])[0] is False, "term が合わなければ断る"
    assert log == L(1, 1), "元のログは書きかえない"


def test_3_食い違いを捨てる():
    r = load("replicate")
    ok, new = r.on_append_entries(L(1, 1, 2, 2), 2, 1, [{"term": 3, "cmd": "y"}])
    assert ok and [e["term"] for e in new] == [1, 1, 3], "食い違う 3 番目から後ろを捨てる"
    ok, new = r.on_append_entries(L(1, 1, 1), 1, 1, [{"term": 1, "cmd": "c2"}])
    assert ok and len(new) == 3, "同じ項目なら、後ろを捨てない（遅れて届いた古い AppendEntries）"


def test_4_確定の規則():
    r = load("replicate")
    log = L(1, 1, 2, 3)
    assert r.commit_index({"b": 4, "c": 0, "d": 0, "e": 0}, log, 3, 5, 0) == 0, "5 台なら自分を入れて 3 台必要"
    assert r.commit_index({"b": 4, "c": 4, "d": 0, "e": 0}, log, 3, 5, 0) == 4
    assert r.commit_index({"b": 3, "c": 3, "d": 0, "e": 0}, log, 3, 5, 0) == 0, "前の term の項目は、数だけで確定しない"
    assert r.commit_index({"b": 3, "c": 3, "d": 0, "e": 0}, log, 3, 5, 1) == 1


def test_5_でたらめに壊しても安全():
    sys.path.insert(0, str(TARGET / "tools"))
    from raft_sim import Sim
    v, r = load("vote"), load("replicate")
    total = 0
    for seed in range(8):
        rnd = random.Random(seed)
        s = Sim(v, r, seed=seed)
        ev, t = [], 300
        while t < 4000:
            n = rnd.choice(s.ids)
            ev += [(t, lambda s, n=n: s.crash(n)), (t + rnd.uniform(200, 700), lambda s, n=n: s.restart(n))]
            t += rnd.uniform(300, 800)
        s.run(5000, client_every=15, events=ev)
        assert s.violations == {"election": 0, "commit": 0}, f"seed {seed}：{s.violations}"
        total += len(s.truth)
    assert total > 500, "注文がほとんど確定していません"
