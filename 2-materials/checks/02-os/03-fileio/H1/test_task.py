"""A01-OS-003-H1 のチェック内容。"""

import json
import os
import tempfile
from pathlib import Path

from helpers import load


class Spy:
    """fsync の代わりに呼ばれ、呼ばれたファイル記述子を覚える。本物の fsync も呼ぶ。"""

    def __init__(self):
        self.calls = []

    def __call__(self, fd):
        self.calls.append(os.fstat(fd))
        os.fsync(fd)


def test_1_入れかえて保存する():
    D = load("durable")
    d = Path(tempfile.mkdtemp())
    p = d / "orders.json"
    p.write_bytes(b"old")
    spy = Spy()
    D.atomic_write(p, b'{"n": 1}', fsync=spy)
    assert p.read_bytes() == b'{"n": 1}'
    assert sorted(os.listdir(d)) == ["orders.json"], "一時ファイルを残さない"
    assert len(spy.calls) >= 2, "ファイルと、フォルダの両方を fsync する"
    import stat
    assert any(stat.S_ISDIR(s.st_mode) for s in spy.calls), "フォルダも fsync する（入れかえを残すため）"
    assert any(stat.S_ISREG(s.st_mode) for s in spy.calls)


def test_2_途中で失敗しても前の中身が残る():
    D = load("durable")
    d = Path(tempfile.mkdtemp())
    p = d / "orders.json"
    p.write_bytes(b"old")

    def boom(fd):
        raise OSError("ディスクがいっぱい")

    try:
        D.atomic_write(p, b"new" * 1000, fsync=boom)
    except OSError:
        pass
    else:
        raise AssertionError("fsync の失敗は、呼んだ側に伝える")
    assert p.read_bytes() == b"old", "書けなかったときは、前の中身のまま"


def test_3_追記と読み戻し():
    D = load("durable")
    d = Path(tempfile.mkdtemp())
    p = d / "log.jsonl"
    assert D.read_records(p) == ([], 0)
    spy = Spy()
    for i in range(3):
        D.append_record(p, {"id": i, "メモ": "テイク"}, fsync=spy)
    assert len(spy.calls) == 3
    assert "テイク" in p.read_text(encoding="utf-8"), "日本語はそのまま（ensure_ascii=False）"
    recs, dropped = D.read_records(p)
    assert [r["id"] for r in recs] == [0, 1, 2] and dropped == 0
    with open(p, "ab") as f:
        f.write(b'{"id": 3, "me')          # 電源が切れて、途中で切れた最後の行
    recs, dropped = D.read_records(p)
    assert [r["id"] for r in recs] == [0, 1, 2] and dropped == 1, "途中で切れた最後の行は捨てて、数える"
    assert json.loads(p.read_text(encoding="utf-8").splitlines()[0])["id"] == 0
