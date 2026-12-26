"""A01-COMP-006-H1 のチェック内容。"""

import unicodedata

from helpers import load

FAMILY = "\U0001F468\u200d\U0001F469\u200d\U0001F467"


def test_1_文字の中を見る():
    T = load("textkey")
    d = T.describe("ガ")
    assert d == [("ガ", "U+30AC", "KATAKANA LETTER GA", "Lo")], f"(文字, U+XXXX, 名前, 種類)：{d}"
    nfd = unicodedata.normalize("NFD", "ガ")
    assert [x[1] for x in T.describe(nfd)] == ["U+30AB", "U+3099"], "NFD のガは、カと濁点の2文字"
    assert T.describe("\U000E0001")[0][2] in ("?", "LANGUAGE TAG"), "名前がない文字は '?'"


def test_2_長さを数える():
    T = load("textkey")
    assert (len(FAMILY), T.utf8_len(FAMILY), T.utf16_len(FAMILY)) == (5, 18, 8), "家族の絵文字は 5文字・18バイト・UTF-16で8"
    assert (T.utf8_len("\U00020BB7"), T.utf16_len("\U00020BB7")) == (4, 2)
    assert T.utf8_len("ガ") == 3 and T.utf8_len("a") == 1


def test_3_比べる鍵():
    T = load("textkey")
    same = ["サクラ ミカ", "ｻｸﾗ ﾐｶ", "さくら みか", "サクラ\u3000ミカ", "サクラミカ", "サクラ \u200bミカ"]
    keys = {T.name_key(s) for s in same}
    assert len(keys) == 1, f"どれも同じ鍵にしよう：{keys}"
    assert T.name_key(unicodedata.normalize("NFD", "ガク")) == T.name_key("ガク")
    assert T.name_key("ｶﾞｸ") == "ガク"
    assert T.name_key("Sakura MIKA") == "sakuramika", "ローマ字は casefold で小文字に"
    for p in ("090-1234-5678", "０９０ー１２３４ー５６７８", "090 1234 5678", "09012345678", "０９０－１２３４－５６７８"):
        assert T.phone_key(p) == "09012345678", f"数字の 0〜9 だけを残そう：{p!r} → {T.phone_key(p)!r}"


def test_4_重なりを探す():
    T = load("textkey")
    rows = [
        {"member_id": "5", "kana": "サトウ ユイ", "phone": "090-1111-2222"},
        {"member_id": "3", "kana": "ｻﾄｳ ﾕｲ", "phone": "０９０１１１１２２２２"},
        {"member_id": "9", "kana": "サトウ ユイ", "phone": "090-3333-4444"},
        {"member_id": "1", "kana": "さとう\u3000ゆい", "phone": "090-1111-2222"},
        {"member_id": "7", "kana": "ババ ガク", "phone": "080-0000-0001"},
        {"member_id": "8", "kana": unicodedata.normalize("NFD", "ババ ガク"), "phone": "080-0000-0001"},
    ]
    assert T.find_duplicates(rows) == [[1, 3, 5], [7, 8]], "同じ名前でも電話が違う人（9）は、別の人"
    assert T.find_duplicates(rows[:1]) == []
