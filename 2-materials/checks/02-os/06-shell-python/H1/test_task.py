"""A01-OS-006-H1 のチェック内容。"""

import json
import tempfile
from pathlib import Path

from helpers import load


def _logs(folder):
    a = Path(folder, "store 1 (old).jsonl")
    b = Path(folder, "store-02.jsonl")
    a.write_text("\n".join([
        json.dumps({"store": 1, "level": "error", "path": "/a", "ms": 10}),
        json.dumps({"store": 1, "level": "info", "path": "/a", "ms": 30}, separators=(", ", ": ")),
        '{"store": 1, "level": "err',
        "",
    ]) + "\n")
    b.write_text("\n".join(json.dumps({"store": 2, "level": "error" if i < 3 else "info", "path": "/b", "ms": i})
                           for i in range(1, 11)) + "\n")
    return [a, b]


def test_1_壊れた行を飛ばして読む():
    q = load("logq")
    with tempfile.TemporaryDirectory() as d:
        recs, bad = q.read_records(_logs(d))
    assert len(recs) == 12 and bad == 1


def test_2_数える():
    q = load("logq")
    with tempfile.TemporaryDirectory() as d:
        recs, _ = q.read_records(_logs(d))
    c = q.count_by(recs, "store", lambda r: r["level"] == "error")
    assert c == {1: 1, 2: 2}
    assert q.count_by(recs, "level") == {"error": 3, "info": 9}
    assert q.top_n({"b": 3, "a": 3, "c": 5}, 2) == [("c", 5), ("a", 3)]


def test_3_百分位():
    q = load("logq")
    assert q.percentile(list(range(1, 11)), 95) == 10
    assert q.percentile(list(range(1, 101)), 95) == 95
    assert q.percentile([5, 1, 3], 50) == 3
    assert q.percentile([], 95) is None
    with tempfile.TemporaryDirectory() as d:
        recs, _ = q.read_records(_logs(d))
    assert q.percentile_by(recs, "path", "ms", 95) == {"/a": 30, "/b": 10}
    assert q.percentile_by(recs, "path", "ms", 50) == {"/a": 10, "/b": 5}
