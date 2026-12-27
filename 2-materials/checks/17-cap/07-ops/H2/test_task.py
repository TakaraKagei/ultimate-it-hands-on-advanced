"""A01-CAP-007-H2 のチェック内容。"""

import re
import sys

from helpers import TARGET

sys.path.insert(0, str(TARGET))
DAY = TARGET / "fixtures" / "day_metrics.jsonl"


def _m():
    import ops.day_report as m
    return m


def test_1_SLIとバジェット():
    m = _m()
    rows = [{"t": "10:00", "route": "R", "total": 1000, "errors": 2, "le100": 900, "le300": 80, "le1000": 15, "over": 5},
            {"t": "10:01", "route": "R", "total": 1000, "errors": 0, "le100": 990, "le300": 10, "le1000": 0, "over": 0},
            {"t": "10:00", "route": "S", "total": 5, "errors": 5, "le100": 5, "le300": 0, "le1000": 0, "over": 0}]
    s = m.sli(rows, "R")
    assert s["total"] == 2000 and abs(s["availability"] - 0.999) < 1e-12 and abs(s["latency"] - 0.99) < 1e-12
    b = m.budget(rows, "R", "availability", 0.999)
    assert abs(b["allowed"] - 2.0) < 1e-9 and b["bad"] == 2 and abs(b["used"] - 1.0) < 1e-9
    assert m.budget(rows, "R", "latency", 0.99)["bad"] == 20, "300 ミリ秒を超えた数＝le1000 ＋ over"


def test_2_悪かった時間帯():
    m = _m()
    rows = []
    for i in range(30):
        bad = 60 if 10 <= i < 13 else 0
        rows.append({"t": f"10:{i:02d}", "route": "R", "total": 100, "errors": bad, "le100": 100, "le300": 0, "le1000": 0, "over": 0})
    w = m.bad_windows(rows, "R", "availability", 0.999, window=5, factor=14.4)
    assert w == [("10:10", "10:16")], f"直近 5 分の窓で数えると、失敗が窓から抜けるまで続く：{w}"
    assert m.bad_windows(rows, "R", "latency", 0.99) == []


def test_3_こもれびの日():
    m = _m()
    rows = m.load(DAY)
    assert len(rows) == 1440
    r = m.report(rows, {"POST /orders": {"availability": 0.999}, "GET /stock": {"latency": 0.99}})
    o, s = r["POST /orders"]["availability"], r["GET /stock"]["latency"]
    assert o["bad"] == 1449 and o["windows"] == [("10:02", "10:09")]
    assert s["bad"] == 1480 and s["windows"] == [("14:33", "14:45")]
    assert round(o["used"] * 100) == 6868 and round(s["used"] * 100) == 87


def _pm():
    return (TARGET / "ops" / "postmortem.md").read_text(encoding="utf-8")


def _section(text, name):
    m = re.search(rf"^## {name}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    assert m, f"「## {name}」の見出しがない"
    return m.group(1)


def test_4_振り返りの中身():
    t = _pm()
    for name in ("概要", "影響", "時系列", "原因", "うまくいったこと", "やること"):
        _section(t, name)
    imp = _section(t, "影響")
    assert re.search(r"1,?449", imp), "影響に、失敗した注文の数（day_report.py で出した数）を書く"
    assert "10:02" in imp and "10:05" in imp and "14:30" in imp, "影響に、いつからいつまでかを書く"
    times = re.findall(r"^\s*[-*]\s*(\d{2}:\d{2})", _section(t, "時系列"), re.M)
    assert len(times) >= 5 and times == sorted(times), "時系列は、時刻の順に 5 行以上"
    for w in ("のせい", "ミスした", "不注意", "犯人", "人為ミス"):
        assert w not in t, f"人を責める言葉「{w}」を使わない"


def test_5_やることに担当と期限():
    rows = [r for r in _section(_pm(), "やること").splitlines() if r.strip().startswith("|")]
    head = [c.strip() for c in rows[0].strip("|").split("|")]
    assert "担当" in head and "期限" in head, "表に「担当」と「期限」の列"
    body = [[c.strip() for c in r.strip("|").split("|")] for r in rows[2:]]
    assert len(body) >= 3, "やることは 3 つ以上"
    for r in body:
        assert r[head.index("担当")], "担当のないやることがある"
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", r[head.index("期限")]), "期限は 2026-12-24 の形"
        assert not re.search(r"気をつける|徹底", r[0]), "「気をつける」「徹底する」は、やることにならない"
