"""A01-CLOUD-005-H1 のチェック内容。fixtures/measured.json は実験で測ったバイト数。"""

import json

from helpers import TARGET, load

FX = TARGET / "fixtures"


def fx(name):
    return json.loads((FX / name).read_text(encoding="utf-8"))


def test_1_段階の単価():
    e = load("estimate")
    tiers = fx("prices.json")["transfer_out_tiers"]
    assert e.tiered(100, tiers) == 1700
    assert e.tiered(10240, tiers) == 10240 * 17
    assert e.tiered(50000, tiers) == 10240 * 17 + 30720 * 13 + 9040 * 11
    assert e.tiered(0, tiers) == 0


def test_2_訪問あたりのバイト数():
    e = load("estimate")
    m, t = fx("measured.json"), fx("traffic.json")
    pv = t["per_visit"]
    assert e.bytes_per_visit(m, "plain", pv, False) == e.bytes_per_visit(m, "plain", pv, True) == 2583910
    assert e.bytes_per_visit(m, "tuned", pv, False) == 2443134
    assert e.bytes_per_visit(m, "tuned", pv, True) == 1899, "戻ってきた人は 304 の返事だけ"
    assert round(e.monthly_transfer_gb(m, "plain", t), 1) == 1443.9
    assert round(e.monthly_transfer_gb(m, "tuned", t), 1) == 546.7
    assert round(e.monthly_log_gb(m["log_bytes_per_request"]["DEBUG"], t["api_requests"]), 2) == 5.07


def test_3_見積もり():
    e = load("estimate")
    m, t, p = fx("measured.json"), fx("traffic.json"), fx("prices.json")
    u = {"compute_hours": {"web.small": 2880}, "nat_hours": 1440, "nat_gb": 12400,
         "transfer_gb": e.monthly_transfer_gb(m, "plain", t),
         "log_gb": e.monthly_log_gb(m["log_bytes_per_request"]["DEBUG"], t["api_requests"]), "storage_gb": 260}
    r = e.estimate(u, p)
    assert r["items"] == {"compute:web.small": 17280, "nat": 124560, "transfer": 24546, "logs": 477, "storage": 910}
    assert r["total"] == 167773
    assert e.estimate({"compute_hours": {"gpu.large": 720}}, p)["items"]["compute:gpu.large"] == 129600
