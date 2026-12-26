"""A01-DATA-003-H2 のチェック内容。"""

import tempfile
from pathlib import Path

from helpers import load


def go(r, p, day, **kw):
    return r.run_day(day, p.DEPS, p.run_task, p.TRIGGER, retry_on=(p.TransientError,), no_retry=(p.DataError,), **kw)


def setup():
    p = load("pipeline")
    p.reset_flaky()
    return load("runner"), p


def test_1_やり直し():
    r, p = setup()
    st = go(r, p, "2026-12-01")
    assert r.summary(st) == {"success": 9} and st["extract_sales"]["attempts"] == 2
    assert r.minutes_spent(st, p.DURATION) == 108
    st = go(r, p, "2026-12-04")
    assert st["extract_weather"]["attempts"] == 3 and r.minutes_spent(st, p.DURATION) == 168


def test_2_止まる日と_いつも動く仕事():
    r, p = setup()
    st = go(r, p, "2026-12-03")
    assert r.summary(st) == {"failed": 1, "success": 4, "upstream_failed": 4}
    assert st["validate"]["attempts"] == 1, "データの誤りは、やり直さない"
    assert st["load"]["status"] == "upstream_failed" and st["notify"]["status"] == "success"
    r2, p2 = setup()
    st = r2.run_day("2026-12-04", p2.DEPS, p2.run_task, p2.TRIGGER, retries=1, retry_on=(p2.TransientError,))
    assert st["extract_weather"]["status"] == "failed" and st["aggregate"]["status"] == "upstream_failed"


def test_3_続きから():
    r, p = setup()
    st = go(r, p, "2026-12-03")
    p.DAILY["2026-12-03"].update(gate="pass", sales=10_871_300, files=120)
    try:
        st2 = go(r, p, "2026-12-03", state=st, clear=["extract_sales"])
        assert r.summary(st2) == {"success": 9}
        assert st2["extract_weather"]["attempts"] == 3, "成功していた天気は、動かさない"
        assert st2["notify"]["attempts"] == 2, "後ろの notify も、もう一度動かす"
        assert st2["aggregate"]["result"]["sales"] == 10_871_300
        assert r.minutes_spent(st2, p.DURATION, st) == 64
    finally:
        p.DAILY["2026-12-03"].update(gate="stop", sales=12681340, files=113)


def test_4_上書きで書く():
    r, _ = setup()
    with tempfile.TemporaryDirectory() as d:
        a = r.write_partition(d, "2026-12-02", {"rows": 952})
        b = r.write_partition(d, "2026-12-02", {"rows": 952})
        assert a == b == Path(d) / "date=2026-12-02.json"
        assert len(list(Path(d).iterdir())) == 1, "何回動かしても、ファイルは 1 つ（一時ファイルも残さない）"
        assert r.load_json(a) == {"rows": 952} and r.load_json(Path(d) / "none.json", {}) == {}
