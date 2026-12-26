"""A01-PROG-009-H2 のチェック内容。"""

from helpers import load


def test_1_並べる():
    V = load("verspec").Version
    order = ["0.9", "1.0a1", "1.0a2", "1.0b1", "1.0rc1", "1.0", "1.0.post1", "1.0.1", "1.1", "1.10", "2.0rc1", "2.0"]
    import random
    shuffled = order[:]
    random.Random(3).shuffle(shuffled)
    assert [str(v) for v in sorted(V.parse(s) for s in shuffled)] == order
    assert V.parse("1.0") == V.parse("1.0.0") and V.parse("1.0") != V.parse("1.0.post0")
    assert len({V.parse("2"), V.parse("2.0"), V.parse("2.0.0")}) == 1, "同じなら hash も同じ"
    assert V.parse("1.0rc1").is_pre and not V.parse("1.0.post1").is_pre
    for bad in ("1.0-beta", "v1.0", "", "1..0"):
        try:
            V.parse(bad)
        except ValueError:
            continue
        raise AssertionError(f"{bad!r} は ValueError")


def test_2_条件():
    S = load("verspec").Spec
    cases = [
        (">=2.0,<3", ["2.0", "2.9.9"], ["1.9", "3.0", "3.0rc1", "2.5rc1"]),
        ("~=2.2", ["2.2", "2.9", "2.2.post1"], ["2.1", "3.0"]),
        ("~=2.2.0", ["2.2.0", "2.2.9"], ["2.3", "2.1.9"]),
        ("==1.4.*", ["1.4", "1.4.0", "1.4.7"], ["1.5", "1.40"]),
        ("!=1.4.*", ["1.3", "1.5"], ["1.4.2"]),
        ("==1.0", ["1.0", "1.0.0"], ["1.0.post1", "1.0.1"]),
        ("<2.0", ["1.9"], ["2.0rc1", "2.0"]),
        (">1.0", ["1.1"], ["1.0.post1", "1.0"]),
        (">=1.0rc1", ["1.0rc2", "1.0", "1.1"], ["1.0b9"]),
        ("", ["0.1", "9.9"], ["1.0rc1"]),
    ]
    for spec, yes, no in cases:
        s = S(spec)
        for v in yes:
            assert s.contains(v), f"{spec!r} は {v} を含む"
        for v in no:
            assert not s.contains(v), f"{spec!r} は {v} を含まない"
    assert S(">=2.0").contains("2.5rc1", pre=True) and not S("<2.0").contains("2.0rc1", pre=True)
    assert not S("!=2.0rc1").contains("2.1rc1"), "!= で pre-release を書いても、pre-release を求めたことにはならない"
    for bad in ("~=1", "=>1.0", ">=1.*", "== "):
        try:
            S(bad)
        except ValueError:
            continue
        raise AssertionError(f"{bad!r} は ValueError")


INDEX = {
    "uitho-points": {"1.8.0": [], "1.9.2": [], "2.0.0": [], "2.1.0": [], "2.2.0rc1": []},
    "uitho-coupon": {"1.3.0": ["uitho-points>=1.8,<2"], "1.4.1": ["uitho-points~=1.9"],
                     "2.0.0": ["uitho-points>=2.1", "uitho-money>=1.2"]},
    "uitho-money": {"1.0.0": [], "1.2.0": [], "1.3.0": []},
    "uitho-receipt": {"0.9.0": ["uitho-money<1.2"], "1.0.0": ["uitho-money>=1.3", "uitho-points>=2.0"]},
}


def test_3_解決():
    vs = load("verspec")
    assert vs.resolve(INDEX, ["uitho-points"]) == {"uitho-points": "2.1.0"}, "pre-release は選ばない"
    assert vs.resolve(INDEX, ["uitho-points"], pre=True) == {"uitho-points": "2.2.0rc1"}
    assert vs.resolve(INDEX, ["uitho-points>=2.0", "Uitho_Coupon"]) == {
        "uitho-points": "2.1.0", "uitho-coupon": "2.0.0", "uitho-money": "1.3.0"}
    assert vs.resolve(INDEX, ["uitho-coupon<2", "uitho-receipt"]) == {
        "uitho-coupon": "1.4.1", "uitho-receipt": "0.9.0", "uitho-points": "1.9.2", "uitho-money": "1.0.0"}, \
        "ぶつかったら、古い版に戻ってやり直す"
    assert vs.resolve(INDEX, ["uitho-coupon<2", "uitho-points<1.9"]) == {"uitho-coupon": "1.3.0",
                                                                          "uitho-points": "1.8.0"}


def test_4_解けないときの説明():
    vs = load("verspec")
    try:
        vs.resolve(INDEX, ["uitho-points<2", "uitho-receipt>=1.0"])
    except vs.ResolutionError as e:
        msg = str(e)
        assert "uitho-points" in msg and "<2" in msg and "uitho-receipt 1.0.0" in msg and ">=2.0" in msg, msg
    else:
        raise AssertionError("解けないときは ResolutionError")
    try:
        vs.resolve(INDEX, ["uitho-nothing"])
    except vs.ResolutionError as e:
        assert "uitho-nothing" in str(e)
    else:
        raise AssertionError("ないパッケージは ResolutionError")
