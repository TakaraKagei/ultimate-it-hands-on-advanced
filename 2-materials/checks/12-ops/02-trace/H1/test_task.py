"""A01-OPS-002-H1 のチェック内容。"""

from helpers import TARGET, load

FIX = TARGET / "fixtures"


def test_1_traceparentを読む():
    t = load("trace")
    ok = t.parse_traceparent("00-0af7651916cd43dd8448eb211c80319c-b7ad6b7169203331-01")
    assert ok == {"trace_id": "0af7651916cd43dd8448eb211c80319c", "parent_id": "b7ad6b7169203331", "sampled": True}
    assert t.parse_traceparent("00-0af7651916cd43dd8448eb211c80319c-b7ad6b7169203331-00")["sampled"] is False
    for bad in ["", "00-" + "0" * 32 + "-b7ad6b7169203331-01", "00-0af7651916cd43dd8448eb211c80319c-" + "0" * 16 + "-01",
                "00-0AF7651916CD43DD8448EB211C80319C-b7ad6b7169203331-01", "ff-0af7651916cd43dd8448eb211c80319c-b7ad6b7169203331-01",
                "00-0af7651916cd43dd8448eb211c8031-b7ad6b7169203331-01"]:
        assert t.parse_traceparent(bad) is None, f"正しくない：{bad!r}"


def test_2_つなぐ():
    t = load("trace")
    sp = t.load(FIX / "spans.jsonl")
    tr = t.traces(sp)
    assert len(sp) == 4965 and len(tr) == 600
    assert t.orphans(sp) == {"pricing": 300}, "pricing は traceparent を受け取っていない"
    one = [{"trace_id": "a", "span_id": "1", "parent_id": None, "start_ns": 0, "end_ns": 100_000_000},
           {"trace_id": "a", "span_id": "2", "parent_id": "1", "start_ns": 10_000_000, "end_ns": 50_000_000},
           {"trace_id": "a", "span_id": "3", "parent_id": "1", "start_ns": 40_000_000, "end_ns": 70_000_000}]
    st = t.self_time(one)
    assert round(st["1"], 6) == 40 and round(st["2"], 6) == 40 and round(st["3"], 6) == 30, "子の重なりは 1 回だけ引く"


def test_3_遅いところを見つける():
    t = load("trace")
    sp = t.load(FIX / "spans.jsonl")
    tr = t.traces(sp)
    sl = t.slowest(sp, 3)
    assert [ms for _, ms in sl] == [655.0, 652.4, 595.2]
    top = t.breakdown(tr[sl[0][0]])
    assert top[0] == (("payment", "fraud check"), 507.4)
    assert top[1][0] == ("inventory", "db: select stock")
    assert t.repeated(tr[sl[0][0]]) == [("GET /reserve", "db: select stock", 12)]


def test_4_ログとつなぐ():
    t = load("trace")
    sp, logs = t.load(FIX / "spans.jsonl"), t.load(FIX / "logs.jsonl")
    tr = t.traces(sp)
    errs = [tid for tid, x in tr.items() if any(s["status"] == "error" for s in x)]
    assert len(errs) == 9
    assert {g["msg"] for g in t.logs_for(logs, errs[0])} == {"支払いに失敗", "注文に失敗"}
