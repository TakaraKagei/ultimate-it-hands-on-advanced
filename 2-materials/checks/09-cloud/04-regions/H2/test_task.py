"""A01-CLOUD-004-H2 のチェック内容。fixtures/region_measured.json は、実験で測った値。"""

import json

from helpers import TARGET, load

FX = TARGET / "fixtures"


def test_1_見積もり():
    r = load("region")
    assert r.commit_ms("async", 0.1, 80) == 0.1 and r.commit_ms("sync", 0.1, 80) == 80.1
    assert r.tps_per_conn(80) == 12.5
    assert r.expected_loss(19445.3, 84.4) == 1642
    assert r.rto_s(60, 1, 60, 120) == 241


def test_2_実験と比べる():
    r = load("region")
    m = json.loads((FX / "region_measured.json").read_text())
    p = r.predict(m)
    assert abs(p["sync_commit_ms"] - m["sync_commit_ms"]) / m["sync_commit_ms"] < 0.05
    assert abs(p["async_loss"] - m["crash_async"]["lost"]) / m["crash_async"]["lost"] < 0.2
    assert m["crash_sync"]["lost"] == 0 and m["crash_async"]["lost"] > 1000


def test_3_案を選ぶ():
    r = load("region")
    d = json.loads((FX / "dr_options.json").read_text(encoding="utf-8"))
    assert r.choose(d["options"], d["requirement"]) == ["warm-standby", "active-active"]
    why = {o["name"]: r.why_not(o, d["requirement"]) for o in d["options"]}
    assert why == {"backup-restore": ["rpo", "rto"], "pilot-light": ["rto"], "warm-standby": [], "sync-standby": ["commit"],
                   "active-active": []}
    loose = {"rpo_s": 86400, "rto_s": 86400, "commit_budget_ms": 100}
    assert r.choose(d["options"], loose)[0] == "backup-restore"
