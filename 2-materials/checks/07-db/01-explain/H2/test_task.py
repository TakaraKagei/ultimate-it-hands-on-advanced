"""A01-DB-001-H2 のチェック内容。"""

from helpers import TARGET, load

PLANS = TARGET / "plans"


def findings(name):
    p = load("plan")
    d = load("diagnose")
    return d.diagnose(p.load(PLANS / f"{name}.json"))


def test_1_列の名前():
    d = load("diagnose")
    f = "((ordered_at >= '2026-12-17 15:00:00+00'::timestamp with time zone) AND (store_id = 7))"
    assert d.filter_columns(f) == ["ordered_at", "store_id"]
    assert d.filter_columns("(((ordered_at AT TIME ZONE 'Asia/Tokyo'::text))::date = '2026-12-24'::date)") == []
    assert d.filter_columns("((o.status = 'pending'::text) AND (o.total > 100))") == ["status", "total"]
    assert d.filter_columns(None) == []


def test_2_読んで捨てる_関数で包む():
    assert [(f.code, f.node) for f in findings("store_week_before")] == [("seq-scan", 3)]
    msg = findings("store_week_before")[0].message
    assert "ordered_at" in msg and "store_id" in msg
    assert [(f.code, f.node) for f in findings("day_func")] == [("seq-scan", 3), ("function-on-column", 3)]
    for name in ("store_week_after", "day_range", "store_week_time_index", "sort_256mb"):
        assert findings(name) == [], name


def test_3_ずれは根っこだけ_つなぎ_並べ替え():
    got = [(f.code, f.node) for f in findings("campaign_stale")]
    assert got == [("join-filter", 1), ("seq-scan", 5), ("misestimate", 5)], got
    assert [(f.code, f.node) for f in findings("sort_4mb")] == [("sort-disk", 0)]
    assert "27,640" in findings("sort_4mb")[0].message


def test_4_小さな計画で境目():
    p = load("plan")
    d = load("diagnose")

    def top(plan):
        return {"Plan": plan, "Execution Time": 1.0}

    def scan(removed, kept, flt="(lower(name) = 'latte'::text)", loops=1):
        return {"Node Type": "Seq Scan", "Relation Name": "products", "Plan Rows": kept, "Actual Rows": kept,
                "Actual Loops": loops, "Actual Total Time": 1.0, "Rows Removed by Filter": removed, "Filter": flt}

    assert d.diagnose(top(scan(9999, 1))) == [], "捨てた行が1万より少なければ知らせない"
    assert [f.code for f in d.diagnose(top(scan(9000, 1001)))] == [], "捨てた割合が9割より少なければ知らせない"
    assert [f.code for f in d.diagnose(top(scan(5000, 1, loops=2)))] == ["seq-scan", "function-on-column"]
    small = {"Node Type": "Seq Scan", "Relation Name": "t", "Plan Rows": 1, "Actual Rows": 900, "Actual Loops": 1,
             "Actual Total Time": 1.0}
    assert d.diagnose(top(small)) == [], "行の数が少なければ、ずれていても知らせない"
    assert p is not None
