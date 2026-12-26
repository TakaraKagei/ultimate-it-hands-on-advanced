"""A01-DB-007-H2 のチェック内容。fixtures/lag_samples.json は、実験室で 0.1 秒ごとに取った遅れの記録。"""

import json

from helpers import TARGET, load


def samples():
    return json.loads((TARGET / "fixtures" / "lag_samples.json").read_text())


def mk(t, cur, rep, lag=0.0):
    return {"t": t, "current": cur, "sent": rep, "replay": rep, "replay_lag": lag}


def test_1_差():
    g = load("lag")
    assert g.lsn("0/10") == 16 and g.lsn("1/0") == 1 << 32
    assert g.lag_bytes(mk(0, "0/2000", "0/1000")) == 0x1000
    assert g.lag_bytes({"t": 0, "current": "0/1", "replay": None, "replay_lag": None}) is None


def test_2_止まった期間():
    g = load("lag")
    s = [mk(0, "0/100", "0/100"), mk(1, "0/500", "0/200", 0.1), mk(2, "0/900", "0/200", 0.1), mk(3, "0/990", "0/200", 0.1),
         mk(4, "0/990", "0/990", 2.9), mk(5, "0/990", "0/990")]
    st = g.stalls(s)
    assert len(st) == 1
    assert (st[0]["start"], st[0]["end"], st[0]["sec"], st[0]["max_bytes"]) == (1, 4, 3, 0x990 - 0x200)
    assert st[0]["reported_lag_mid"] == 0.1, "まん中（3つのうち2つめ）の記録の replay_lag"
    assert g.stalls(s, min_sec=5) == []
    assert g.stalls([mk(0, "0/1", "0/1"), mk(1, "0/1", "0/1"), mk(2, "0/1", "0/1")]) == [], "差がなければ止まったとは言わない"


def test_3_本物の記録():
    g = load("lag")
    s = samples()
    st = g.stalls(s)
    assert len(st) == 1, st
    x = st[0]
    assert 3.5 <= x["sec"] <= 5, "レプリカを約4秒止めた"
    assert x["max_bytes"] > 100_000_000
    assert x["reported_lag_mid"] < 1, "止まっているあいだ、replay_lag は古い値のまま（遅れを小さく見せる）"


def test_4_追いつく速さ():
    g = load("lag")
    s = [mk(0, "0/0", "0/0"), mk(0.5, "0/F00000", "0/100000"), mk(1.0, "0/F00000", "0/F00000")]
    assert g.replay_rate(s) == (0xF00000 - 0x100000) / 0.5
    assert g.replay_rate(samples()) > 10_000_000


def test_5_見積もり():
    g = load("lag")
    r = g.recovery_time(base_gb=200, copy_mb_s=100, wal_mb_per_h=1000, hours_since_base=24, replay_mb_s=40)
    assert r == {"copy_sec": 2048.0, "replay_sec": 600.0, "total_sec": 2648.0}
    assert g.worst_loss_sec(60) == 60.0
    assert g.worst_loss_sec(60, replica=True, replica_lag_s=0.5) == 0.5
