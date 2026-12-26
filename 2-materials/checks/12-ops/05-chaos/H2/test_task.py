"""A01-OPS-005-H2 のチェック内容。"""

import random

from helpers import TARGET, load

FIX = TARGET / "fixtures"


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def test_1_ブレーカーの状態():
    r = load("resilience")
    clk = Clock()
    b = r.Breaker(threshold=3, open_s=2.0, clock=clk)
    for _ in range(2):
        assert b.allow()
        b.record(False)
    assert b.state == "closed"
    b.record(True)
    for _ in range(3):
        b.record(False)
    assert b.state == "open" and not b.allow(), "続けて 3 回で開く（途中の成功で数え直す）"
    clk.t = 1.9
    assert not b.allow()
    clk.t = 2.0
    assert b.allow() and b.state == "half_open" and not b.allow(), "半開では 1 件だけ通す"
    b.record(False)
    assert b.state == "open" and not b.allow()
    clk.t = 4.0
    assert b.allow()
    b.record(True)
    assert b.state == "closed" and b.allow()


def test_2_待つ間隔():
    r = load("resilience")
    rng = random.Random(5)
    v = [round(r.backoff_ms(a, 100, 2000, rng), 1) for a in range(6)]
    assert v == [62.3, 148.4, 318.1, 754.0, 1183.8, 1844.6]
    rng = random.Random(1)
    assert all(0 <= r.backoff_ms(10, 100, 2000, rng) <= 2000 for _ in range(200)), "上限 cap を超えない"


def test_3_タイムアウトを決める():
    r = load("resilience")
    c = load("chaos") if (TARGET / "chaos.py").exists() else None
    import json
    fr = [json.loads(x) for x in (FIX / "frontend.jsonl").read_text(encoding="utf-8").splitlines()]
    lat = r.item_latencies(fr, "resilient")
    assert len(lat) == 1280 and r.choose_timeout(lat, 0.001) == 43.8 and r.choose_timeout(lat, 0.01) == 38.6
    assert r.choose_timeout([5, 1, 3, 2, 4], 0.2) == 4
    del c


def test_4_ブレーカーの記録():
    r = load("resilience")
    import json
    fr = [json.loads(x) for x in (FIX / "frontend.jsonl").read_text(encoding="utf-8").splitlines()]
    k = r.breaker_timeline(fr, "kill_b")
    assert k["first_skip"] == 8208.8 and [res for _, res in k["trials"]] == ["refused", "refused", "refused", "ok"] and k["recovered_at"] == 16235.1
    s = r.breaker_timeline(fr, "slow_b")
    assert s["recovered_at"] == 17653.6 and len(s["trials"]) == 4
