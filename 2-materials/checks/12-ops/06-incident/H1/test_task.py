"""A01-OPS-006-H1 のチェック内容。"""

from helpers import TARGET, load

FIX = TARGET / "fixtures"


def team(t):
    i = load("incident")
    return i, i.load(FIX / f"events_{t}.jsonl"), i.load(FIX / f"metrics_{t}.jsonl")


def test_1_大事な時刻():
    i, ev, me = team("B")
    assert i.key_times(ev, me) == {"detect": 5, "ack": 6, "declare": 8, "mitigate": 19, "resolve": 44}
    i, ev, me = team("A")
    kt = i.key_times(ev, me)
    assert kt == {"detect": 5, "ack": 16, "declare": None, "mitigate": 68, "resolve": 67}
    assert kt["resolve"] < kt["mitigate"], "A は、失敗が止まる前に解決と宣言した"
    assert i.mitigated_at([{"t_min": 0, "requests": 100, "failed": 0}, {"t_min": 1, "requests": 100, "failed": 5},
                           {"t_min": 2, "requests": 100, "failed": 1}]) == 2


def test_2_影響():
    i, _, me = team("A")
    assert i.impact(me) == {"failed": 7350, "budget_pct": 56.5}
    i, _, me = team("B")
    assert i.impact(me) == {"failed": 1815, "budget_pct": 14.0}


def test_3_知らせの間():
    i, ev, _ = team("A")
    assert i.update_gaps(ev) == {"updates": [69], "max_gap": 62}
    i, ev, _ = team("B")
    assert i.update_gaps(ev) == {"updates": [10, 24, 38, 46], "max_gap": 14}


def test_4_勝手な作業と効かなかった作業():
    i, ev, me = team("A")
    assert i.freelancing(ev) == [(31, "kato", "restart_db"), (39, "sato", "scale_payment"), (66, "sato", "rollback")]
    assert i.ineffective(ev, me) == [(31, "restart_db"), (39, "scale_payment")]
    i, ev, me = team("B")
    assert i.freelancing(ev) == [] and i.ineffective(ev, me) == []
