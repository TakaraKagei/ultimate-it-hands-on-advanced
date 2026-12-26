"""A01-COMP-007-H1 のチェック内容。"""

from helpers import load


def test_1_計算する():
    V = load("minivm")
    code = [("PUSH", 6), ("PUSH", 7), ("BINOP", "*"), ("PUSH", 2), ("BINOP", "-"), ("RETURN",)]
    assert V.run(code) == (40, 6), "6 × 7 − 2 ＝ 40。命令は6つ"
    assert V.run([("PUSH", 17), ("PUSH", 5), ("BINOP", "//"), ("RETURN",)])[0] == 3
    assert V.run([("PUSH", 17), ("PUSH", 5), ("BINOP", "%"), ("RETURN",)])[0] == 2
    assert V.run([("PUSH", 3), ("PUSH", 5), ("CMP", "<"), ("RETURN",)])[0] is True


def test_2_変数とリスト():
    V = load("minivm")
    env = {"p": [380, 450, 520]}
    code = [("LOAD", "p"), ("PUSH", 1), ("INDEX",), ("STORE", "x"), ("LOAD", "p"), ("LEN",), ("RETURN",)]
    assert V.run(code, env) == (3, 7)
    assert env["x"] == 450, "STORE は env を書き換える"
    assert V.run([("PUSH", 1), ("STORE", "a")]) == (None, 2), "RETURN がなければ None"


def test_3_ジャンプとループ():
    V = load("minivm")
    # i = 0; s = 0; while i < 5: s += i; i += 1; return s
    code = [("PUSH", 0), ("STORE", "i"), ("PUSH", 0), ("STORE", "s"),
            ("LOAD", "i"), ("PUSH", 5), ("CMP", "<"), ("JUMP_IF_FALSE", 17),
            ("LOAD", "s"), ("LOAD", "i"), ("BINOP", "+"), ("STORE", "s"),
            ("LOAD", "i"), ("PUSH", 1), ("BINOP", "+"), ("STORE", "i"), ("JUMP", 4),
            ("LOAD", "s"), ("RETURN",)]
    assert V.run(code) == (10, 4 + 5 * 13 + 4 + 2), "0＋1＋2＋3＋4 ＝ 10。命令の数も数えよう"


def test_4_まちがいを知らせる():
    V = load("minivm")
    for code, why in (([("NOPE",)], "知らない命令"), ([("BINOP", "+")], "スタックが空"),
                      ([("LOAD", "x"), ("RETURN",)], "知らない名前"), ([("JUMP", 0)], "終わらないループ")):
        try:
            V.run(code, max_steps=1000)
        except V.VMError:
            pass
        else:
            raise AssertionError(f"{why}のときは VMError にしよう")
