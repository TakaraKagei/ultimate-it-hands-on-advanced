"""A01-OS-004-H1 のチェック内容。期待する値は、systemd 257 の systemd-analyze calendar で確かめたもの。"""

from datetime import datetime as D

from helpers import load

BASE = D(2026, 12, 27, 10, 30, 0)


def test_1_数の集合にする():
    c = load("oncalendar")
    assert c.parse_field("*", 1, 12) == set(range(1, 13))
    assert c.parse_field("1,15", 1, 31) == {1, 15}
    assert c.parse_field("1..5", 1, 31) == {1, 2, 3, 4, 5}
    assert c.parse_field("0/15", 0, 59) == {0, 15, 30, 45}
    assert c.parse_field("8..18/5", 0, 23) == {8, 13, 18}
    p = c.parse("Mon..Fri *-*-* 02:30")
    assert p["weekdays"] == {0, 1, 2, 3, 4} and p["hour"] == {2} and p["minute"] == {30} and p["second"] == {0}


def test_2_次に動く時刻():
    c = load("oncalendar")
    cases = {
        "daily": [D(2026, 12, 28, 0, 0), D(2026, 12, 29, 0, 0)],
        "weekly": [D(2026, 12, 28, 0, 0), D(2027, 1, 4, 0, 0)],
        "Mon..Fri *-*-* 02:30": [D(2026, 12, 28, 2, 30), D(2026, 12, 29, 2, 30)],
        "Sat,Sun 10:00": [D(2027, 1, 2, 10, 0), D(2027, 1, 3, 10, 0)],
        "*:0/15": [D(2026, 12, 27, 10, 45), D(2026, 12, 27, 11, 0)],
        "Mon *-*-1..7 04:00": [D(2027, 1, 4, 4, 0), D(2027, 2, 1, 4, 0)],
        "*-*-* 08..18:00/30": [D(2026, 12, 27, 11, 0), D(2026, 12, 27, 11, 30)],
    }
    for spec, want in cases.items():
        assert c.iterations(spec, BASE, 2) == want, spec


def test_3_ちょうどの時刻は含まない():
    c = load("oncalendar")
    assert c.next_elapse("*-*-* 02:30:00", D(2026, 12, 28, 2, 30)) == D(2026, 12, 29, 2, 30)
    assert c.next_elapse("*-02-30 00:00", BASE) is None


def test_4_止まっていたあいだに逃した回数():
    c = load("oncalendar")
    last, now = D(2026, 12, 24, 3, 0), D(2026, 12, 27, 9, 0)
    assert c.missed("*-*-* 02:30:00", last, now) == 3
    assert c.runs_at_boot("*-*-* 02:30:00", last, now, persistent=True) == 1
    assert c.runs_at_boot("*-*-* 02:30:00", last, now, persistent=False) == 0
    assert c.runs_at_boot("*-*-* 02:30:00", D(2026, 12, 27, 3, 0), now, persistent=True) == 0
    line = "    Next elapse: Mon 2026-12-28 02:30:00 JST"
    assert c.parse_line(line) == D(2026, 12, 28, 2, 30)
