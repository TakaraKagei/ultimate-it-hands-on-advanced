"""A01-OPS-007-H2 のチェック内容。"""

from helpers import TARGET, load

GZ = TARGET / "fixtures" / "app_1h.jsonl.gz"


def data():
    return load("logcost").load(GZ), load("logpolicy")


def test_1_素朴な方針():
    rows, p = data()
    warn = p.drop_below(rows)
    assert len(warn) == 70
    assert p.evaluate(rows, warn) == {"bytes_pct": 0.5, "errors_complete": 0.0, "slow_kept": 0.0, "pii_lines": 0}
    assert p.error_rate(warn, "/orders") is None, "WARN だけでは、失敗の割合を求められない"
    info = p.evaluate(rows, p.drop_below(rows, "INFO"))
    assert info["bytes_pct"] == 37.8 and info["pii_lines"] == 1776


def test_2_同じIDなら同じ答え():
    _, p = data()
    assert p.keep_hash("r000123", 0.1) == p.keep_hash("r000123", 0.1)
    kept = sum(p.keep_hash(f"r{i:06d}", 0.1) for i in range(20000))
    assert 1800 < kept < 2200
    assert p.redact({"a": "x sato1@example.com y", "b": {"email": "k@ex.org"}, "c": [1]}) == \
        {"a": "x ***@example.com y", "b": {"email": "***@ex.org"}, "c": [1]}


def test_3_リクエストごとの方針():
    rows, p = data()
    sm = p.smart(rows)
    assert len(sm) == 2519
    assert p.evaluate(rows, sm) == {"bytes_pct": 3.9, "errors_complete": 1.0, "slow_kept": 1.0, "pii_lines": 0}
    assert all("sample_rate" in r for r in sm)
    assert not any(r.get("job") for r in sm) and not any(r["route"] == "/healthz" for r in sm)


def test_4_重みで数え直す():
    rows, p = data()
    sm = p.smart(rows)
    assert p.error_rate(rows, "/orders") == 1.97
    assert p.error_rate(sm, "/orders") == 2.21
    assert p.error_rate(sm, "/orders", weighted=False) == 17.16, "重みなしだと、大事なものを全部残した分だけ高く出る"
