"""A01-DB-001-H1 のチェック内容。計画は、教室のパソコンで記録したもの（plans/）を使う。"""

import json
import tempfile
from pathlib import Path

from helpers import TARGET, load

PLANS = TARGET / "plans"


def near(a, b, tol=0.06):
    return abs(a - b) <= tol


def test_1_節を並べる():
    p = load("plan")
    top = p.load(PLANS / "store_week_before.json")
    assert near(top["Execution Time"], 27.13)
    ns = p.nodes(top)
    assert [n["type"] for n in ns] == ["Aggregate", "Gather Merge", "Sort", "Seq Scan"]
    assert [n["depth"] for n in ns] == [0, 1, 2, 3] and [n["parent"] for n in ns] == [None, 0, 1, 2]
    assert ns[3]["relation"] == "orders" and ns[3]["loops"] == 3 and near(ns[3]["rows"], 125.67)
    assert ns[0]["id"] == 0 and ns[0]["raw"]["Node Type"] == "Aggregate"


def test_2_並列の時間と自分の時間():
    p = load("plan")
    ns = p.nodes(p.load(PLANS / "store_week_before.json"))
    scan = ns[3]
    # Gather Merge の下は 3つのプロセス（ワーカー2＋リーダー）で動く。1回あたりの時間 × 回数 ÷ 3
    assert near(scan["total_ms"], scan["raw"]["Actual Total Time"]), "Gather の下では、回数を掛けたあと、プロセスの数で割る"
    assert near(scan["self_ms"], scan["total_ms"])
    assert near(ns[1]["self_ms"], ns[1]["total_ms"] - ns[2]["total_ms"])
    stale = p.nodes(p.load(PLANS / "campaign_stale.json"))
    mat = next(n for n in stale if n["type"] == "Materialize")
    assert near(mat["total_ms"], mat["raw"]["Actual Total Time"] * 4000, 1), "Gather の外では、1回あたり × 回数"
    loop = stale[1]
    assert loop["type"] == "Nested Loop" and near(loop["self_ms"], 9702.6, 1)
    assert all(n["self_ms"] >= 0 for n in stale)


def test_3_ずれと重い節():
    p = load("plan")
    top = p.load(PLANS / "campaign_stale.json")
    ns = p.nodes(top)
    scan = ns[-1]
    assert near(p.misestimate(scan), 26666.67, 0.1)
    assert p.misestimate({"est_rows": 0, "rows": 0}) == 1.0
    assert p.misestimate({"est_rows": 0, "rows": 5}) == 5.0
    assert p.misestimate({"est_rows": 400, "rows": 20}) == 20.0
    assert [n["id"] for n in p.hottest(top, 2)] == [1, 3]
    idx = p.nodes(p.load(PLANS / "store_week_after.json"))[3]
    assert idx["relation"] == "orders_store_time", "索引だけを読む節は Index Name を使う"


def test_4_木の形で見せる():
    p = load("plan")
    top = p.load(PLANS / "campaign_stale.json")
    lines = p.render(top).splitlines()
    assert len(lines) == len(p.nodes(top)) + 1
    assert lines[1].startswith("★") and "Nested Loop" in lines[1]
    assert sum(line.startswith("★") for line in lines) == 1
    assert "Materialize" in lines[3] and "×4000" in lines[3] and "80,000" in lines[3]
    assert "16215.7" in lines[-1]
    with tempfile.TemporaryDirectory() as tmp:
        tiny = [{"Plan": {"Node Type": "Result", "Plan Rows": 1, "Actual Rows": 1.0, "Actual Loops": 1,
                          "Actual Total Time": 0.01}, "Execution Time": 0.02}]
        f = Path(tmp) / "t.json"
        f.write_text(json.dumps(tiny))
        assert p.render(p.load(f)).splitlines()[0].startswith("★Result")
