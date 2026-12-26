"""A01-OS-003-H2 のチェック内容。"""

import os
import tempfile
from pathlib import Path

from helpers import load


def counter():
    calls = []

    def f(fd):
        calls.append(fd)
        os.fsync(fd)
    return f, calls


def test_1_batch件ごとにfsync():
    G = load("grouplog")
    p = Path(tempfile.mkdtemp()) / "log.jsonl"
    f, calls = counter()
    log = G.GroupLog(p, batch=10, fsync=f)
    for i in range(25):
        log.append({"id": i})
    assert len(calls) == 2 and log.fsync_calls == 2, "25件で、10件目と20件目の2回"
    assert log.written == 25 and log.durable == 20 and log.at_risk() == 5
    log.close()
    assert len(calls) == 3 and log.durable == 25 and log.at_risk() == 0, "閉じるときに残りを fsync"
    assert len(p.read_text().splitlines()) == 25


def test_2_withと閉じたあと():
    G = load("grouplog")
    p = Path(tempfile.mkdtemp()) / "log.jsonl"
    f, calls = counter()
    with G.GroupLog(p, batch=100, fsync=f) as log:
        log.append({"id": 1})
        log.sync()
        log.sync()
    assert len(calls) == 1, "書いていないのに fsync しない"
    try:
        log.append({"id": 2})
    except ValueError:
        pass
    else:
        raise AssertionError("閉じたあとの append は ValueError")
    try:
        G.GroupLog(p, batch=0)
    except ValueError:
        pass
    else:
        raise AssertionError("batch が0は ValueError")


def test_3_batch1は毎回():
    G = load("grouplog")
    p = Path(tempfile.mkdtemp()) / "log.jsonl"
    f, calls = counter()
    with G.GroupLog(p, batch=1, fsync=f) as log:
        for i in range(5):
            log.append({"id": i})
            assert log.at_risk() == 0
    assert len(calls) == 5
