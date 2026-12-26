"""A01-VIRT-006-H1 のチェック内容。"""

from helpers import load

PROG = [("mov", "a", 3), ("mov", "b", 65), ("cli",), ("out", "b"), ("dec", "a"), ("jnz", "a", 3),
        ("mov", "f", 1), ("popf", "f"), ("pushf", "g"), ("hlt",)]


def test_1_そのまま動かす():
    t = load("toyvm")
    s = t.run_native(PROG)
    assert s["regs"] == {"a": 0, "b": 65, "f": 1, "g": 1} and s["if"] == 1 and s["serial"] == [65, 65, 65]
    assert s["exits"] == 0
    s2 = t.run_native([("mov", "x", 0), ("popf", "x"), ("pushf", "y"), ("sti",), ("hlt",)])
    assert s2["regs"]["y"] == 0 and s2["if"] == 1


def test_2_トラップしてまねる():
    t = load("toyvm")
    s = t.run_trap_emulate(PROG)
    assert s["serial"] == [65, 65, 65] and s["exits"] == 4, "cli 1回 + out 3回がトラップする"
    assert s["if"] == 0, "popf は特権命令でないので、トラップせず黙って無視される → ゲストの割り込みの許可が戻らない"
    assert not t.same(t.run_native(PROG), s)
    ok = [("mov", "a", 2), ("cli",), ("out", "a"), ("sti",), ("hlt",)]
    assert t.same(t.run_native(ok), t.run_trap_emulate(ok)), "注意が要る命令がみな特権命令なら、同じ結果になる"


def test_3_書きかえてから動かす():
    t = load("toyvm")
    assert t.translate([("popf", "f"), ("out", "a"), ("pushf", "g")]) == [("vmcall", ("popf", "f")), ("out", "a"),
                                                                         ("vmcall", ("pushf", "g"))]
    s = t.run_translated(PROG)
    assert t.same(t.run_native(PROG), s) and s["exits"] == 6
    s2 = t.run_translated([("cli",), ("pushf", "y"), ("hlt",)])
    assert s2["regs"]["y"] == 0, "pushf も、ゲストのぶんの値（vif）を見せる"


def test_4_準仮想化():
    t = load("toyvm")
    each = [("mov", "a", 100), ("out", "a"), ("dec", "a"), ("jnz", "a", 1), ("hlt",)]
    batch = [("mov", "a", 100), ("mov", "c", 0), ("mov", "one", 1), ("put", "a"), ("add", "c", "one"), ("dec", "a"),
             ("jnz", "a", 3), ("kick", "c"), ("hlt",)]
    e, b = t.run_trap_emulate(each), t.run_trap_emulate(batch)
    assert e["exits"] == 100 and b["exits"] == 1
    assert b["serial"] == e["serial"] == list(range(100, 0, -1))


def test_5_終わらない():
    t = load("toyvm")
    try:
        t.run_native([("mov", "a", 1), ("jnz", "a", 1)], limit=1000)
    except t.Fault:
        pass
    else:
        raise AssertionError("limit を超えたら Fault")
