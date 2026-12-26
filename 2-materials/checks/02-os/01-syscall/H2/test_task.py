"""A01-OS-001-H2 のチェック内容。"""

import os
import tempfile

from helpers import load


class Fake:
    """書き込みを記録する、にせの raw_write。一度に limit バイトまでしか書かない。"""

    def __init__(self, limit=None):
        self.data = bytearray()
        self.calls = 0
        self.limit = limit

    def __call__(self, b):
        self.calls += 1
        n = len(b) if self.limit is None else min(len(b), self.limit)
        self.data += b[:n]
        return n


def test_1_ためてから書く():
    B = load("buffered")
    f = Fake()
    log = B.BufferedLog(f, size=100)
    for i in range(10):
        log.write(b"0123456789")          # ちょうど100バイトで1回書く
    assert f.calls == 1 and len(f.data) == 100
    log.write(b"abc")
    assert f.calls == 1, "size に届くまでは書かない"
    log.close()
    assert f.calls == 2 and bytes(f.data).endswith(b"abc")
    assert log.calls == 2


def test_2_一部しか書けないとき():
    B = load("buffered")
    f = Fake(limit=7)
    with B.BufferedLog(f, size=1000) as log:
        log.write(b"x" * 50)
    assert bytes(f.data) == b"x" * 50, "書けたのが一部だけなら、残りをくり返し書く"
    assert f.calls == 8


def test_3_本物のファイルに書く():
    B = load("buffered")
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "out.log")
        fd = os.open(p, os.O_WRONLY | os.O_CREAT)
        line = "2026-12-25 駅前店 520円\n".encode()
        log = B.BufferedLog(lambda b: os.write(fd, b), size=65536)
        for _ in range(10000):
            log.write(line)
        log.close()
        os.close(fd)
        assert open(p, "rb").read() == line * 10000
        assert log.calls <= len(line) * 10000 // 65536 + 2, f"書き出しの回数を減らそう：{log.calls}回"
        try:
            log.write(b"x")
        except ValueError:
            pass
        else:
            raise AssertionError("閉じたあとの write は ValueError にしよう")
