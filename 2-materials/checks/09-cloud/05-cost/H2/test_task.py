"""A01-CLOUD-005-H2 のチェック内容。fixtures/billing_2026-12.csv は、練習用に作った 12 月の請求の明細。"""

import json

from helpers import TARGET, load

FX = TARGET / "fixtures"


def rows():
    return load("watch").load(FX / "billing_2026-12.csv")


def test_1_日ごと():
    w = load("watch")
    r = rows()
    s = w.daily(r)
    assert len(s) == 25 and sum(s.values()) == 170059
    assert list(s)[0] == "2026-12-01"
    by = w.daily(r, "service")
    assert by[("2026-12-01", "EC2")] == sum(x["cost_yen"] for x in r if x["date"] == "2026-12-01" and x["service"] == "EC2")


def test_2_急に増えた():
    w = load("watch")
    r = rows()
    s = w.daily(r)
    assert w.anomalies(s)[:2] == ["2026-12-10", "2026-12-11"]
    assert w.changes(r) == [("2026-12-10", "NatGateway-Bytes(GB)", 179, 3802), ("2026-12-15", "Logs-Ingest(GB)", 138, 1111),
                            ("2026-12-18", "gpu.large-hours", 0, 4300)], "値ごとに見ると、合計では埋もれる増え方も見つかる"
    base = [f"2026-12-{d:02d}" for d in range(3, 10)]
    assert w.contributors(r, "2026-12-10", base)[0] == ("NatGateway-Bytes(GB)", 3622)


def test_3_予想と知らせ():
    w = load("watch")
    r = rows()
    s = w.daily(r)
    b = json.loads((FX / "budget.json").read_text())
    f = w.forecast_month_end(s, b["days_in_month"])
    assert f == 239838
    assert w.budget_alerts(sum(s.values()), f, b["budget_yen"], b["alerts"]) == [("actual", 0.8), ("actual", 1.0), ("forecast", 1.0)]
    early = {k: v for k, v in s.items() if k <= "2026-12-12"}
    fe = w.forecast_month_end(early, 31)
    assert w.budget_alerts(sum(early.values()), fe, b["budget_yen"], b["alerts"]) == [("forecast", 1.0)], "予想の知らせは、実績より早く鳴る"
    assert w.untagged_share(r) == 0.202
