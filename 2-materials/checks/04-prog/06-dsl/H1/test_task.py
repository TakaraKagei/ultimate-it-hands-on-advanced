"""A01-PROG-006-H1 のチェック内容。"""

from helpers import load


def err(P, text, line, col, rules=False):
    try:
        (P.parse_rules if rules else P.parse_expr)(text)
    except P.RuleSyntaxError as e:
        assert (e.line, e.col) == (line, col), f"{text!r}：{e.line}行{e.col}列（{line}行{col}列のはず）"
        assert str(e).startswith(f"{line}行{col}列：")
        return e
    raise AssertionError(f"{text!r} は RuleSyntaxError")


def test_1_字句():
    P = load("rules_parse")
    toks = P.tokenize('rule "ランチ": when hour >= 11.5 # コメント\n  and x != "a\\"b"')
    got = [(t.kind, t.value, t.line, t.col) for t in toks]
    assert got == [("KW", "rule", 1, 1), ("STRING", "ランチ", 1, 6), ("OP", ":", 1, 11), ("KW", "when", 1, 13),
                   ("NAME", "hour", 1, 18), ("OP", ">=", 1, 23), ("NUMBER", 11.5, 1, 26), ("KW", "and", 2, 3),
                   ("NAME", "x", 2, 7), ("OP", "!=", 2, 9), ("STRING", 'a"b', 2, 12), ("EOF", None, 2, 18)], got
    assert P.tokenize("10")[0].value == 10 and isinstance(P.tokenize("10")[0].value, int)


def test_2_結びつきの強さ():
    P = load("rules_parse")
    assert P.parse_expr("1 + 2 * 3") == ("bin", "+", ("num", 1), ("bin", "*", ("num", 2), ("num", 3)))
    assert P.parse_expr("10 - 4 - 3") == ("bin", "-", ("bin", "-", ("num", 10), ("num", 4)), ("num", 3)), "左から"
    assert P.parse_expr("(1 + 2) * 3")[2] == ("bin", "+", ("num", 1), ("num", 2))
    assert P.parse_expr("-x * 2") == ("bin", "*", ("neg", ("name", "x")), ("num", 2))
    assert P.parse_expr('not a == "b" or c and d') == (
        "bin", "or", ("not", ("bin", "==", ("name", "a"), ("str", "b"))), ("bin", "and", ("name", "c"), ("name", "d")))
    assert P.parse_expr("min(1, max(2, 3))") == ("call", "min", [("num", 1), ("call", "max", [("num", 2), ("num", 3)])])
    assert P.parse_expr("f()") == ("call", "f", []) and P.parse_expr("true") == ("bool", True)


def test_3_ルール():
    P = load("rules_parse")
    text = '# 例\nrule "A": when total >= 1000 then 100\nrule "B": when rank == "gold"\n  then total * 0.1\n'
    assert P.parse_rules(text) == [
        ("rule", "A", ("bin", ">=", ("name", "total"), ("num", 1000)), ("num", 100)),
        ("rule", "B", ("bin", "==", ("name", "rank"), ("str", "gold")), ("bin", "*", ("name", "total"), ("num", 0.1)))]
    assert P.parse_rules("  # なし\n") == []


def test_4_まちがいの場所():
    P = load("rules_parse")
    err(P, "1 + * 2", 1, 5)
    err(P, "1 +", 1, 4)
    err(P, "(1 + 2", 1, 7)
    err(P, "1 2", 1, 3)
    err(P, "1 < 2 < 3", 1, 7)
    err(P, '"abc', 1, 1)
    err(P, "a.b", 1, 2)
    e = err(P, 'rank = "gold"', 1, 6)
    assert "==" in e.msg, "= を書いたら == のことだと教える"
    err(P, 'rule "A": when x then', 1, 22, rules=True)
    err(P, 'rule A: when x then 1', 1, 6, rules=True)


def test_5_深さの上限():
    P = load("rules_parse")
    for text in ["(" * 5000 + "1" + ")" * 5000, "-" * 5000 + "1", "not " * 5000 + "x", " + ".join(["x"] * 5000)]:
        try:
            P.parse_expr(text)
        except P.RuleSyntaxError:
            pass
        except RecursionError:
            raise AssertionError("RecursionError ではなく RuleSyntaxError にする")
        else:
            raise AssertionError("深すぎる式は RuleSyntaxError")
    P.parse_expr("(" * 50 + "1" + ")" * 50)
    P.parse_expr(" + ".join(["x"] * 50))
