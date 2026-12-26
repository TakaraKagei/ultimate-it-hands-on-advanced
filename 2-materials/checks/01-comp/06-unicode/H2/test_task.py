"""A01-COMP-006-H2 のチェック内容。"""

import unicodedata

from helpers import load

FAMILY = "\U0001F468\u200d\U0001F469\u200d\U0001F467"


def test_1_問題を見つける():
    V = load("validate")
    assert V.problems("サクラ ミカ") == set()
    assert V.problems("ｻｸﾗ\u200b") == {"halfwidth_kana", "invisible"}
    assert V.problems(unicodedata.normalize("NFD", "ガ")) == {"not_nfc"}
    assert V.problems("ab\x07") == {"control"}
    assert V.problems("sakur\u0430@example.com") == {"mixed_script"}, "ラテン文字の中に、キリル文字の а"
    assert V.problems("café") == set(), "é はラテン文字。混ざっていない"
    assert V.problems("サクラ", max_bytes=8) == {"too_long"}
    assert V.problems("サクラ", max_bytes=9) == set()


def test_2_保存する形にする():
    V = load("validate")
    assert V.clean("  \u200bサクラ ミカ\x07 ") == "サクラ ミカ"
    assert V.clean(unicodedata.normalize("NFD", "ガク")) == "ガク"
    assert V.clean("㈱こもれび①") == "㈱こもれび①", "NFKC はしない（見た目が変わる）"
    assert V.clean("ｻｸﾗ") == "ｻｸﾗ", "半角カナは problems で知らせる。勝手に変えない"


def test_3_文字の途中で切らない():
    V = load("validate")
    assert V.truncate_utf8("サクラガ", 11) == "サクラ"
    assert V.truncate_utf8("abc", 10) == "abc"
    assert V.truncate_utf8(unicodedata.normalize("NFD", "サクラガ"), 12) == "サクラ", "カだけ残して濁点を落とさない"
    for n in range(1, 18):
        t = V.truncate_utf8("A" + FAMILY, n + 1)
        assert t in ("A", "A" + FAMILY), f"絵文字の途中で切らない：{n + 1}バイト → {t!r}"
    s = "こもれび珈琲 ﾃｽﾄ店"
    for n in range(0, 40):
        t = V.truncate_utf8(s, n)
        assert len(t.encode()) <= n and s.startswith(t)
