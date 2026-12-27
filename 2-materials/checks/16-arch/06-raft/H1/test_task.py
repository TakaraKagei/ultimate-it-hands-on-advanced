"""A01-ARCH-006-H1 のチェック内容。シミュレーターのログの部分は、選挙だけ確かめるための簡単な代わりを使う。"""

import random
import sys
import types

from helpers import TARGET, load


def _me(term=3, voted=None, lt=2, li=5):
    return {"term": term, "voted_for": voted, "last_term": lt, "last_index": li}


def _req(term=3, cand="n1", lt=2, li=5):
    return {"term": term, "candidate": cand, "last_term": lt, "last_index": li}


def test_1_過半数と待ち時間():
    v = load("vote")
    assert [v.majority(n) for n in (1, 3, 4, 5)] == [1, 2, 3, 3]
    rnd = random.Random(1)
    t = [v.election_timeout(rnd, 150, 300) for _ in range(1000)]
    assert 150 <= min(t) and max(t) <= 300 and len(set(t)) > 900


def test_2_ログの新しさ():
    v = load("vote")
    assert v.log_up_to_date(2, 5, 3, 1) is True, "term が大きければ短くても新しい"
    assert v.log_up_to_date(3, 1, 2, 9) is False, "term が小さければ長くても古い"
    assert v.log_up_to_date(2, 5, 2, 5) is True and v.log_up_to_date(2, 5, 2, 4) is False


def test_3_投票の規則():
    v = load("vote")
    assert v.on_request_vote(_me(), _req(term=2)) == (False, 3, None), "古い term の頼みには入れない"
    assert v.on_request_vote(_me(), _req()) == (True, 3, "n1")
    assert v.on_request_vote(_me(voted="n2"), _req()) == (False, 3, "n2"), "同じ term で 2 人には入れない"
    assert v.on_request_vote(_me(voted="n1"), _req()) == (True, 3, "n1")
    assert v.on_request_vote(_me(voted="n2"), _req(term=4)) == (True, 4, "n1"), "新しい term なら入れ直せる"
    assert v.on_request_vote(_me(), _req(term=4, lt=1, li=9)) == (False, 4, None), "ログが古い候補には入れない（term は進める）"


def _stub():
    """ログの複製の、簡単な代わり（届いたものを後ろに足すだけ。確定はしない）。"""
    return types.SimpleNamespace(on_append_entries=lambda log, pi, pt, es: (True, list(log[:pi]) + list(es)),
                                 commit_index=lambda match, log, term, n, cur: cur)


def test_4_リーダーが決まる():
    sys.path.insert(0, str(TARGET / "tools"))
    from raft_sim import Sim
    v, r = load("vote"), _stub()
    for seed in range(20):
        s = Sim(v, r, seed=seed).run(2000)
        assert s.first_leader_at is not None and s.first_leader_at < 1000, f"seed {seed} でリーダーが決まらない"
        assert s.violations["election"] == 0


def test_5_リーダーが落ちても():
    sys.path.insert(0, str(TARGET / "tools"))
    from raft_sim import Sim
    v, r = load("vote"), _stub()
    s = Sim(v, r, seed=3).run(800, client_every=20)
    old = s.leader()
    s.crash(old.id)
    s.run(2500, client_every=20)
    new = s.leader()
    assert new is not None and new.id != old.id and new.term > old.term
    assert s.violations["election"] == 0
