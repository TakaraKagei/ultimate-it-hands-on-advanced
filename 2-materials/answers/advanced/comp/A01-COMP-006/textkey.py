"""文字の中を見て、同じ人を見つけるための「比べる鍵」を作る（A01-COMP-006-H1 の模範解答）。"""

import unicodedata


def describe(s):
    """s の1文字ずつについて (文字, "U+XXXX", 名前, 種類) のリストを返す。名前がなければ "?"。"""
    return [(c, f"U+{ord(c):04X}", unicodedata.name(c, "?"), unicodedata.category(c)) for c in s]


def utf8_len(s):
    """UTF-8 にしたときのバイト数。"""
    return len(s.encode("utf-8"))


def utf16_len(s):
    """UTF-16 にしたときの単位（2バイト）の数。JavaScript の length と同じ数。"""
    return len(s.encode("utf-16-le")) // 2


def _drop(c):
    return c.isspace() or unicodedata.category(c) == "Cf"


def name_key(s):
    """名前（かな）を比べるための鍵。NFKC → 空白と見えない文字を除く → ひらがなをカタカナに → casefold。"""
    t = unicodedata.normalize("NFKC", s)
    t = "".join(c for c in t if not _drop(c))
    t = "".join(chr(ord(c) + 0x60) if "\u3041" <= c <= "\u3096" else c for c in t)
    return t.casefold()


def phone_key(s):
    """電話番号を比べるための鍵。NFKC のあと、0〜9 の数字だけを残す。"""
    t = unicodedata.normalize("NFKC", s)
    return "".join(c for c in t if "0" <= c <= "9")


def find_duplicates(rows):
    """rows（member_id・kana・phone を持つ辞書のリスト）から、鍵が同じ会員の組を探す。

    (name_key(kana), phone_key(phone)) が同じ会員を1組にし、2人以上の組だけを、
    member_id の小さい順に並べたリストのリストで返す（組どうしも、先頭の member_id の順）。
    """
    groups = {}
    for r in rows:
        k = (name_key(r["kana"]), phone_key(r["phone"]))
        groups.setdefault(k, []).append(int(r["member_id"]))
    out = [sorted(v) for v in groups.values() if len(v) >= 2]
    return sorted(out)
