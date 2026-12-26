"""A01-VIRT-005-H1 のチェック内容。"""

import json

from helpers import TARGET, load


def test_1_一回の計算():
    h = load("hpa_sim")
    assert h.desired(2, 100, 50) == 4, "ceil(2 × 100 / 50) = 4"
    assert h.desired(3, 90, 50) == 6, "ceil(3 × 1.8) = ceil(5.4) = 6"
    assert h.desired(4, 54, 50) == 4, "比 1.08 は許容 0.1 の中なので、変えない"
    assert h.desired(4, 56, 50) == 5, "比 1.12 は許容の外。ceil(4.48) = 5"
    assert h.desired(4, 45, 50) == 4 and h.desired(4, 30, 50) == 3
    assert h.desired(3, None, 50) is None, "使用率が決まらない（requests がない）ときは None"


def test_2_増やす上限と安定化の窓():
    h = load("hpa_sim")
    assert h.up_limit(2) == 6 and h.up_limit(10) == 20, "15 秒で 100% 増と 4 台増の多いほう"
    hist = []
    assert h.step(2, 500, 50, 2, 8, hist, 0) == 6, "提案 20 は上限 8 に、さらに 1 回で増やせるのは 6 台まで"
    assert h.step(6, 500, 50, 2, 8, hist, 15) == 8
    assert h.step(8, 10, 50, 2, 8, hist, 30, window=60) == 8, "60 秒の窓の中に、8 台の提案が残っている"
    assert h.step(8, 10, 50, 2, 8, hist, 60, window=60) == 8
    assert h.step(8, 10, 50, 2, 8, hist, 91, window=60) == 2, "窓から大きな提案が出たら、最小まで減らす"
    assert h.step(2, None, 50, 2, 8, [], 0) == 2, "提案がなければそのまま"


def test_3_本物の記録と比べる():
    h = load("hpa_sim")
    d = json.loads((TARGET / "fixtures" / "k8s_measured.json").read_text(encoding="utf-8"))["hpa"]
    rows = h.replay(d["rows"], d["target"], d["min"], d["max"])
    assert rows and all(len(r) == 3 for r in rows)
    up = [r for r in rows if r[1] >= r[2]]
    hit = sum(1 for _, mine, real in rows if mine == real)
    assert hit / len(rows) >= 0.6, f"記録の desired と同じになった行が少ない（{hit}/{len(rows)}）"
    assert len(up) >= len(rows) * 0.8, "記録より小さくなるのは、減らすのを窓で待っている行くらいのはず"


def test_4_設定を比べる():
    h = load("hpa_sim")
    demand = [0] * 4 + [240] * 20 + [80] * 12 + [0] * 12
    sim = h.simulate(demand, 100, 50, 2, 8, 60)
    assert len(sim) == len(demand) and sim[0] == {"t": 0, "util": 0.0, "replicas": 2, "ready": 2}
    reps = [s["replicas"] for s in sim]
    assert max(reps) >= 5 and reps[23] in (5, 6), "240m を 50% で受けると 5 台前後に落ち着く"
    assert reps[-1] == 2, "需要がなくなり、窓を過ぎたら最小に戻る"
    long_ = h.simulate(demand, 100, 50, 2, 8, 300)
    assert long_[40]["replicas"] > 2 and sim[40]["replicas"] == 2, "600 秒の時点：窓が 60 秒なら減っているが、300 秒ならまだ減らない"
    s = h.summary(sim, demand, 100)
    assert set(s) == {"pod_minutes", "overload_steps", "max_replicas"}
    assert h.summary(long_, demand, 100)["pod_minutes"] > s["pod_minutes"], "窓が長いほど、台数 × 時間は増える"
