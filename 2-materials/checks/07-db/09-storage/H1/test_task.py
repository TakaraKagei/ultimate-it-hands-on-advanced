"""A01-DB-009-H1 のチェック内容。書いている途中で切れたファイルや、ビットが化けたファイルから、正しく戻せるかを確かめる。"""

import random
import struct
import zlib

import tempfile
from pathlib import Path

from helpers import load


def ops(n, seed=0):
    rng = random.Random(seed)
    out = []
    for i in range(n):
        k = f"k{rng.randint(0, 30):02d}".encode()
        if rng.random() < 0.2:
            out.append((b"D", k, b""))
        else:
            out.append((b"P", k, bytes(rng.randint(0, 255) for _ in range(rng.randint(0, 40)))))
    return out


def test_1_形():
    w = load("wal")
    rec = w.encode(b"P", b"ab", b"xyz")
    body = b"P" + struct.pack("<I", 2) + b"ab" + struct.pack("<I", 3) + b"xyz"
    assert rec == struct.pack("<II", len(body), zlib.crc32(body)) + body
    dbody = b"D" + struct.pack("<I", 2) + b"ab" + struct.pack("<I", 0)
    assert w.encode(b"D", b"ab") == struct.pack("<II", 11, zlib.crc32(dbody)) + dbody
    try:
        w.encode(b"X", b"k")
        raise AssertionError("P と D 以外は ValueError")
    except ValueError:
        pass


def test_2_読む():
    w = load("wal")
    o = ops(50)
    data = b"".join(w.encode(*x) for x in o)
    recs, good = w.decode(data)
    assert recs == o and good == len(data)
    assert w.replay([(b"P", b"a", b"1"), (b"P", b"b", b"2"), (b"D", b"a", b""), (b"D", b"z", b"")]) == {b"b": b"2"}


def test_3_途中で切れた():
    w = load("wal")
    o = ops(40, seed=1)
    recs = [w.encode(*x) for x in o]
    data = b"".join(recs)
    ends = [sum(len(r) for r in recs[:i]) for i in range(len(recs) + 1)]
    for cut in range(0, len(data) + 1, 7):
        got, good = w.decode(data[:cut])
        n = max(i for i, e in enumerate(ends) if e <= cut)
        assert got == o[:n] and good == ends[n], f"{cut} バイトで切れたとき、そこまでに書き終えた {n} 件だけ"


def test_4_化けた():
    w = load("wal")
    o = ops(30, seed=2)
    recs = [w.encode(*x) for x in o]
    data = bytearray(b"".join(recs))
    pos = sum(len(r) for r in recs[:12]) + 10
    data[pos] ^= 0x40
    got, good = w.decode(bytes(data))
    assert got == o[:12], "CRC が合わない記録の手前で止まる"
    assert good == sum(len(r) for r in recs[:12])


def test_5_ファイル():
    with tempfile.TemporaryDirectory() as d:
        _test_5_ファイル(Path(d))


def _test_5_ファイル(tmp_path):
    w = load("wal")
    p = tmp_path / "wal.log"
    log = w.WAL(p, sync="always")
    o = ops(25, seed=3)
    for x in o:
        log.append(*x)
    assert log.syncs == 25, "always は1件ごとに fsync"
    log.close()
    data = p.read_bytes()
    p.write_bytes(data + w.encode(b"P", b"half", b"value")[:9])
    again = w.WAL(p, sync="batch")
    assert again.recovered == o and again.truncated == 9
    assert p.stat().st_size == len(data), "読めない末尾は切り落とす"
    again.append(b"P", b"new", b"1")
    again.append(b"P", b"new2", b"2")
    assert again.syncs == 0, "batch は commit まで fsync しない"
    again.commit()
    assert again.syncs == 1
    again.close()
    third = w.WAL(p)
    assert w.replay(third.recovered) == {**w.replay(o), b"new": b"1", b"new2": b"2"}
    third.reset()
    third.close()
    assert w.WAL(p).recovered == []
