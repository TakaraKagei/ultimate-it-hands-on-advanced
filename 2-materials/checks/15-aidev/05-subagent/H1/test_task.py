"""A01-AIDEV-005-H1 のチェック内容。"""

import sys
import time

from helpers import TARGET, load

ROOT = TARGET / "fixtures" / "logs"


def _files():
    files = sorted(p.name for p in ROOT.glob("*.log"))
    return files, {f: (ROOT / f).stat().st_size for f in files}


def _worker():
    sys.path.insert(0, str(TARGET / "tools"))
    import mock_worker
    return mock_worker


def test_1_大きい順にいちばん軽い仕事へ():
    o = load("orchestrate")
    t = o.plan(["a", "b", "c", "d"], {"a": 50, "b": 40, "c": 30, "d": 25}, 2)
    assert [x["files"] for x in t] == [["a", "d"], ["b", "c"]]
    assert [x["id"] for x in t] == ["t1", "t2"]
    assert len(o.plan(["a", "b"], {"a": 1, "b": 1}, 5)) == 2


def test_2_全部のファイルを1回ずつ():
    o = load("orchestrate")
    files, sizes = _files()
    t = o.plan(files, sizes, 4)
    got = sorted(f for x in t for f in x["files"])
    assert got == files
    s = [x["size"] for x in t]
    assert max(s) - min(s) < max(sizes.values())


def test_3_並べて動かすと速い():
    o = load("orchestrate")
    mw = _worker()
    files, sizes = _files()
    t = o.plan(files, sizes, 4)
    t0 = time.perf_counter()
    r = o.run_all(t, lambda i: mw.Worker(ROOT, f"s{i}"), max_workers=4, timeout=30)
    sec = time.perf_counter() - t0
    assert [x["id"] for x in r] == ["t1", "t2", "t3", "t4"]
    assert sec < 3.0, f"{sec:.1f} 秒かかりました。並べて動かしていますか"


def test_4_失敗しても残りは受け取る():
    o = load("orchestrate")
    mw = _worker()
    files, sizes = _files()
    t = o.plan(files, sizes, 3)
    bad = t[1]["files"][0]
    r = o.run_all(t, lambda i: mw.Worker(ROOT, f"s{i}", crash_on=[bad]), max_workers=3, timeout=30)
    assert "error" in r[1] and "RuntimeError" in r[1]["error"]
    assert "claims" in r[0] and "claims" in r[2]


def test_5_短い報告と数え方():
    o = load("orchestrate")
    mw = _worker()
    files, sizes = _files()
    t = o.plan(files, sizes, 4)
    r = o.run_all(t, lambda i: mw.Worker(ROOT, f"s{i}"), max_workers=4, timeout=30)
    b = [o.brief(x, 300) for x in r]
    assert all(len(x) <= 300 for x in b)
    assert any("07-payments.log:1326" in x for x in b)
    assert o.brief({"id": "t9", "error": "x"}).startswith("[t9]")
    acc = o.accounting(r, b)
    assert acc["worker_chars"] == sum(sizes.values()) or acc["worker_chars"] > 1_900_000
    assert acc["main_chars"] == sum(len(x) for x in b) and acc["failed"] == []
