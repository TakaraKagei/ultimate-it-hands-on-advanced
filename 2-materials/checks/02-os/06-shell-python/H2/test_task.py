"""A01-OS-006-H2 のチェック内容。"""

import shutil
import tempfile
import time
from pathlib import Path

from helpers import TARGET, load


def test_1_空白のある名前も見つける():
    r = load("runner")
    with tempfile.TemporaryDirectory() as d:
        for name in ["store 41 (old).jsonl", "store-01.jsonl", "notes.txt"]:
            Path(d, name).write_text("{}\n")
        Path(d, "sub").mkdir()
        Path(d, "sub", "x.jsonl").write_text("{}\n")
        got = [p.relative_to(d).as_posix() for p in r.find_files(d)]
    assert got == ["store 41 (old).jsonl", "store-01.jsonl", "sub/x.jsonl"]
    assert r.shell_quote(["wc", "-l", "store 41 (old).jsonl"]) == "wc -l 'store 41 (old).jsonl'"


def test_2_jqをシェルなしで動かす():
    r = load("runner")
    if shutil.which("jq") is None:
        return
    with tempfile.TemporaryDirectory() as d:
        f = Path(d, "a b; rm -rf x.jsonl")
        f.write_text('{"store": 1, "level": "error"}\n{"store": 2, "lev\n{"store":3,"level":"error"}\n')
        assert r.jq_lines('select(.level=="error") | .store', [f]) == ["1", "3"]


def test_3_同時に動かす():
    r = load("runner")
    t = time.perf_counter()
    res = r.parallel_map(lambda x: (time.sleep(0.1), x * 2)[1], list(range(8)), 4)
    took = time.perf_counter() - t
    assert res == [0, 2, 4, 6, 8, 10, 12, 14] and took < 0.6, took


def test_4_危ない一行の命令():
    r = load("runner")
    script = (TARGET / "review" / "yamada_oneliners.sh").read_text()
    assert r.audit(script) == [(5, "grep-json"), (8, "jq-strict"), (11, "ls-loop"), (14, "xargs-no-null"),
                               (18, "unquoted-var")]
    good = """find out/logs -name '*.jsonl' -print0 | xargs -0 -P 4 -n 1 jq -R -r 'fromjson? | .store'
rm -rf -- "$OLD"
"""
    assert r.audit(good) == []
