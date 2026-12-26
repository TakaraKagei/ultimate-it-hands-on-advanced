"""A01-COMP-001-H1 のチェック内容。"""

import sys
import tempfile
from pathlib import Path

from helpers import TARGET, load

C_OK = r"""
#include <stdio.h>
#include <stdlib.h>
int main(int argc, char **argv) {
    printf("first %s\n", argc > 1 ? argv[1] : "0");
    printf("second 2.5\n");
    printf("これは数ではない 行\n");
    return 0;
}
"""


def test_1_コンパイルして動かす():
    b = load("cbench")
    d = Path(tempfile.mkdtemp())
    (d / "ok.c").write_text(C_OK)
    exe = b.compile_c(d / "ok.c", d / "ok", "-O1")
    assert Path(exe).exists(), "compile_c は、できた実行ファイルのパスを返そう"
    out = b.run_once(d / "ok", [7])
    assert out == {"first": 7.0, "second": 2.5}, f"「名前 値」の行だけを {{名前: 数}} にしよう：{out}"


def test_2_コンパイルの失敗():
    b = load("cbench")
    d = Path(tempfile.mkdtemp())
    (d / "bad.c").write_text("int main(void) { return 0 }\n")
    try:
        b.compile_c(d / "bad.c", d / "bad")
    except RuntimeError as e:
        assert "error" in str(e) or "エラー" in str(e) or "expected" in str(e), "エラーの文（cc の stderr）を含めよう"
    else:
        raise AssertionError("コンパイルに失敗したら、RuntimeError にしよう")


def test_3_中央値():
    b = load("cbench")
    d = Path(tempfile.mkdtemp())
    script = d / "vary.py"
    (d / "count.txt").write_text("0")
    script.write_text(f"""#!{sys.executable}
from pathlib import Path
c = Path({str(d / 'count.txt')!r})
i = int(c.read_text())
c.write_text(str(i + 1))
print("t", [5, 1, 9, 3, 7][i % 5])
print("u", 10)
""")
    script.chmod(0o755)
    r = b.measure(script, [], repeats=5)
    assert r == {"t": 5, "u": 10}, f"5回動かして、名前ごとの中央値を返そう：{r}"
    assert (d / "count.txt").read_text() == "5", "repeats 回だけ動かそう"
