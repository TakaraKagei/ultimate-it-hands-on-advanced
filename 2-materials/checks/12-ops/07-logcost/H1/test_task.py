"""A01-OPS-007-H1 のチェック内容。"""

from helpers import TARGET, load

GZ = TARGET / "fixtures" / "app_1h.jsonl.gz"


def test_1_読んでバイトを数える():
    c = load("logcost")
    rows = c.load(GZ)
    assert len(rows) == 68669
    assert sum(r["_bytes"] for r in rows) == 11241104
    assert rows[0]["_bytes"] > 50 and "_bytes" in rows[-1]


def test_2_どこが多いか():
    c = load("logcost")
    rows = c.load(GZ)
    top = c.volume_by(rows)
    assert top[0] == (("DEBUG", "/items"), 3494393, 0.3109)
    assert top[1][0] == ("DEBUG", "cache_warmer") and top[3][0] == ("INFO", "/healthz")
    lv = dict((k, b) for k, b, _ in c.volume_by(rows, key=lambda r: r["level"]))
    assert lv == {"DEBUG": 6994093, "INFO": 4186181, "ERROR": 56280, "WARN": 4550}
    assert c.field_bytes(rows, "sql") == 1704807 and c.field_bytes(rows, "stack") == 52080


def test_3_圧縮():
    c = load("logcost")
    assert c.gzip_ratio(GZ) == 18.4


def test_4_費用():
    c = load("logcost")
    d = c.gib_per_day(11241104, 200)
    assert round(d, 2) == 50.25
    assert c.monthly_cost(d, 30) == {"gib_month": 1507.5, "ingest": 728.77, "retention": 0.0, "total": 728.77}
    assert c.monthly_cost(d, 400)["retention"] == 185.93
    assert c.monthly_cost(1.0)["ingest"] == 0.0, "30 GiB は無料の 50 GiB に収まる"
