"""A01-DB-009-H2 のチェック内容。ランダムな操作を、辞書と比べる。途中で閉じずに開き直す（落ちたふり）・まとめ直しも混ぜる。"""

import random

import tempfile
from pathlib import Path

from helpers import load


def key(i):
    return f"user:{i:05d}".encode()


def test_1_読み書き():
    with tempfile.TemporaryDirectory() as d:
        _test_1_読み書き(Path(d))


def _test_1_読み書き(tmp_path):
    m = load("lsm")
    db = m.LSM(tmp_path / "db", memtable_limit=4)
    db.put(b"b", b"2")
    db.put(b"a", b"1")
    db.put(b"c", b"3")
    assert db.get(b"a") == b"1" and db.get(b"zz") is None
    assert db.sstables == 0
    db.put(b"d", b"4")
    assert db.sstables == 1, "メモリの表が limit 件になったら書き出す"
    db.delete(b"a")
    assert db.get(b"a") is None, "消した印が、古い SSTable の値を隠す"
    assert db.scan() == [(b"b", b"2"), (b"c", b"3"), (b"d", b"4")]
    assert db.scan(b"b", b"d") == [(b"b", b"2"), (b"c", b"3")]
    names = (tmp_path / "db" / "MANIFEST").read_text().split()
    assert names == ["sst-000001.sst"]


def test_2_落ちても戻る():
    with tempfile.TemporaryDirectory() as d:
        _test_2_落ちても戻る(Path(d))


def _test_2_落ちても戻る(tmp_path):
    m = load("lsm")
    rng = random.Random(1)
    model = {}
    db = m.LSM(tmp_path / "db", memtable_limit=50, sync="never")
    for step in range(3000):
        k = key(rng.randint(0, 400))
        if rng.random() < 0.25:
            db.delete(k)
            model.pop(k, None)
        else:
            v = str(step).encode()
            db.put(k, v)
            model[k] = v
        if step % 700 == 699:
            db.wal.f.flush()
            db = m.LSM(tmp_path / "db", memtable_limit=50, sync="never")    # close せずに開き直す
        if step % 1100 == 1099:
            db.compact()
    for i in range(0, 401, 7):
        assert db.get(key(i)) == model.get(key(i)), key(i)
    assert db.scan() == sorted(model.items())
    assert db.scan(key(100), key(200)) == sorted((k, v) for k, v in model.items() if key(100) <= k < key(200))


def test_3_まとめ直し():
    with tempfile.TemporaryDirectory() as d:
        _test_3_まとめ直し(Path(d))


def _test_3_まとめ直し(tmp_path):
    m = load("lsm")
    db = m.LSM(tmp_path / "db", memtable_limit=100)
    for r in range(5):
        for i in range(100):
            db.put(key(i), f"{r}".encode())
    for i in range(0, 100, 2):
        db.delete(key(i))
    db.flush()
    assert db.sstables == 6
    before = sum(p.stat().st_size for p in (tmp_path / "db").glob("sst-*.sst"))
    db.compact()
    files = sorted(p.name for p in (tmp_path / "db").glob("sst-*.sst"))
    assert db.sstables == 1 and len(files) == 1, "古い SSTable は消す"
    assert (tmp_path / "db" / "MANIFEST").read_text().split() == files
    after = (tmp_path / "db" / files[0]).stat().st_size
    assert after < before / 5, "古い値と消した印を捨てる"
    assert db.scan() == [(key(i), b"4") for i in range(1, 100, 2)]
    db.close()
    again = m.LSM(tmp_path / "db", memtable_limit=100)
    assert again.get(key(3)) == b"4" and again.get(key(4)) is None


def test_4_ブルームフィルタ():
    with tempfile.TemporaryDirectory() as d:
        _test_4_ブルームフィルタ(Path(d))


def _test_4_ブルームフィルタ(tmp_path):
    m = load("lsm")
    b = m.Bloom(10_000, 7)
    for i in range(1000):
        b.add(key(i))
    assert all(b.might_contain(key(i)) for i in range(1000)), "入れたキーは必ず「あるかも」"
    fp = sum(b.might_contain(key(i)) for i in range(10_000, 20_000)) / 10_000
    assert fp < 0.03, f"1キー10ビットなら、まちがいは 1% ほど（{fp:.3f}）"
    db = m.LSM(tmp_path / "db", memtable_limit=200)
    for i in range(2000):
        db.put(key(i), b"v")
    assert db.sstables == 10
    db.reads = 0
    for i in range(5000, 6000):
        assert db.get(key(i)) is None
    assert db.reads < 300, f"ないキーで、SSTable をほとんど読まない（{db.reads} 回）"
    db.reads = 0
    assert db.get(key(5)) == b"v"
    assert db.reads <= 2, "新しい SSTable から順に探し、見つかったら止める"


def test_5_書きかけのSSTable():
    with tempfile.TemporaryDirectory() as d:
        _test_5_書きかけのSSTable(Path(d))


def _test_5_書きかけのSSTable(tmp_path):
    m = load("lsm")
    db = m.LSM(tmp_path / "db", memtable_limit=10)
    for i in range(10):
        db.put(key(i), b"old")
    for i in range(5):
        db.put(key(i), b"new")
    src = (tmp_path / "db" / "sst-000001.sst").read_bytes()
    (tmp_path / "db" / "sst-000002.sst").write_bytes(src[: len(src) // 2])   # MANIFEST に入る前に落ちた
    again = m.LSM(tmp_path / "db", memtable_limit=10)
    assert again.sstables == 1, "MANIFEST にない SSTable は使わない"
    assert not (tmp_path / "db" / "sst-000002.sst").exists(), "使わない SSTable は消す"
    assert again.get(key(1)) == b"new" and again.get(key(7)) == b"old", "まだ書き出していない分は WAL から戻す"
    again.put(key(20), b"x")
    for i in range(30, 40):
        again.put(key(i), b"y")
    assert again.get(key(20)) == b"x"
