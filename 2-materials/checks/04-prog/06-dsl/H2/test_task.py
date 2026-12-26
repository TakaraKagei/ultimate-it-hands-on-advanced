"""A01-PROG-006-H2 のチェック内容。"""

from helpers import load

ENV = {"total": 1200, "items": 6, "rank": "gold", "hour": 12, "weekday": True, "rain": False}


def ev(text, env=ENV, budget=10000):
    P, E = load("rules_parse"), load("rules_eval")
    return E.evaluate(P.parse_expr(text), env, budget)


def bad(text, env=ENV, budget=10000):
    P, E = load("rules_parse"), load("rules_eval")
    try:
        E.evaluate(P.parse_expr(text), env, budget)
    except E.RuleError:
        return
    raise AssertionError(f"{text!r} は RuleError")


def test_1_計算():
    assert ev("1 + 2 * 3") == 7 and ev("10 - 4 - 3") == 3 and ev("total * 0.1") == 120.0
    assert ev("-(2 + 3)") == -5 and ev("7 / 2") == 3.5
    assert ev('rank == "gold" and hour >= 11') is True
    assert ev("min(300, floor(total * 0.05))") == 60 and ev("max(1, 2)") == 2
    assert ev("not rain") is True and ev('"a" < "b"') is True and ev("1 == 1.0") is True


def test_2_種類のまちがい():
    for text in ["total + rank", "true + 1", "not total", "total and true", "-rank", '1 == "1"', "1 < true",
                 "1 / 0", "unknown + 1", "open(1)", "min(1)", 'max("a", "b")', '1 < "a"']:
        bad(text)


def test_3_短絡():
    assert ev("false and (1 / 0 > 0)") is False and ev("true or unknown") is True, "左で決まれば右は計算しない"


def test_4_計算の上限():
    bad(" + ".join(["1"] * 90), budget=50)
    assert ev(" + ".join(["1"] * 90)) == 90


def test_5_名前の検査():
    P, E = load("rules_parse"), load("rules_eval")
    rules = P.parse_rules('rule "A": when itmes >= 5 then min(300, totl)\nrule "B": when rain then pow(2, 3)')
    assert E.check(rules, set(ENV)) == ["A：知らない名前 itmes", "A：知らない名前 totl", "B：知らない関数 pow"]
    assert E.check(P.parse_rules('rule "C": when rain then 1'), set(ENV)) == []


def test_6_ルールを当てる():
    P, E = load("rules_parse"), load("rules_eval")
    rules = P.parse_rules('rule "ランチ": when hour >= 11 and hour < 14 then 100\n'
                          'rule "ゴールド": when rank == "gold" then total * 0.1\n'
                          'rule "大きすぎ": when items > 100 then 99999\n'
                          'rule "マイナス": when true then -50\n'
                          'rule "端数": when items >= 6 then 120.9')
    assert E.apply_rules(rules, ENV) == (120, "ゴールド"), "いちばん大きい割引（同じなら先のルール）"
    assert E.apply_rules(rules, {**ENV, "rank": "normal", "items": 1}) == (100, "ランチ")
    assert E.apply_rules(rules, {**ENV, "rank": "normal", "items": 1, "hour": 20}) == (0, None)
    assert E.apply_rules(rules, {**ENV, "items": 200, "total": 500}) == (500, "大きすぎ"), "total をこえない"
    for text in ['rule "X": when 1 then 1', 'rule "X": when true then "a"']:
        try:
            E.apply_rules(P.parse_rules(text), ENV)
        except E.RuleError:
            pass
        else:
            raise AssertionError(f"{text} は RuleError")
