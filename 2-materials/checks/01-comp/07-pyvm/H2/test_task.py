"""A01-COMP-007-H2 のチェック内容。"""

import random

from helpers import load


def as_function(src, names):
    body = "\n".join("    " + line for line in src.splitlines())
    ns = {}
    exec(f"def f({', '.join(names)}):\n{body}\n", ns)
    return ns["f"]


def same(src, **env):
    C = load("compiler")
    V = load("minivm")
    want = as_function(src, list(env))(**env)
    got, _ = V.run(C.compile_src(src), dict(env))
    assert got == want, f"Python と同じ答えにしよう：\n{src}\nPython：{want}　minivm：{got}"


def test_1_式と代入():
    same("x = 1 + 2 * 3\nreturn x - 4 // 3")
    same("return (a + b) * (a - b) % 7", a=12, b=5)
    same("x = p[2]\nreturn x * len(p)", p=[3, 1, 4, 1, 5])
    same("return a <= b", a=3, b=3)


def test_2_ifとwhile():
    same("if a > 10:\n    r = 1\nelse:\n    r = 2\nreturn r", a=11)
    same("if a > 10:\n    r = 1\nelse:\n    r = 2\nreturn r", a=10)
    same("r = 0\nif a == 3:\n    r = 5\nreturn r", a=4)
    src = "s = 0\ni = 0\nwhile i < len(p):\n    if p[i] % 2 == 0:\n        s += p[i]\n    else:\n        s -= 1\n    i += 1\nreturn s"
    rng = random.Random(1)
    for _ in range(5):
        same(src, p=[rng.randint(0, 99) for _ in range(rng.randint(0, 30))])


def test_3_定数をたたみこむ():
    C = load("compiler")
    assert C.compile_src("x = 60 * 60 * 24") == [("PUSH", 86400), ("STORE", "x")], "定数だけの式は、翻訳のときに計算しておく"
    assert C.compile_src("x = 60 * 60 * 24", fold=False) == [
        ("PUSH", 60), ("PUSH", 60), ("BINOP", "*"), ("PUSH", 24), ("BINOP", "*"), ("STORE", "x")]
    assert C.compile_src("x = a * (2 + 3)")[1] == ("PUSH", 5)


def test_4_使えないものを知らせる():
    C = load("compiler")
    for src in ("for i in p:\n    pass", "x = 'abc'", "x = f(1)", "x, y = 1, 2"):
        try:
            C.compile_src(src)
        except ValueError:
            pass
        else:
            raise AssertionError(f"使えない書き方は ValueError にしよう：{src!r}")
