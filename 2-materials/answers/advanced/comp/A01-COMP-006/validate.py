"""取り込む前に、文字の問題を見つけて、保存してよい形にする（A01-COMP-006-H2 の模範解答）。"""

import unicodedata

SCRIPTS = ("LATIN", "CYRILLIC", "GREEK")


def _script(c):
    name = unicodedata.name(c, "")
    for s in SCRIPTS:
        if name.startswith(s):
            return s
    return None


def problems(s, max_bytes=None):
    """s の問題を、次の記号の集合で返す。

    "invisible"：見えない書式の文字（種類 Cf。ゼロ幅スペースなど）
    "control"：制御文字（種類 Cc）
    "halfwidth_kana"：半角カナ（U+FF61〜U+FF9F）
    "not_nfc"：NFC にすると変わる
    "mixed_script"：ラテン文字・キリル文字・ギリシャ文字のうち、2種類以上が混ざっている
    "too_long"：max_bytes が指定され、UTF-8 のバイト数がそれを超える
    """
    out = set()
    for c in s:
        cat = unicodedata.category(c)
        if cat == "Cf":
            out.add("invisible")
        elif cat == "Cc":
            out.add("control")
        if "\uff61" <= c <= "\uff9f":
            out.add("halfwidth_kana")
    if unicodedata.normalize("NFC", s) != s:
        out.add("not_nfc")
    if len({_script(c) for c in s if c.isalpha()} - {None}) >= 2:
        out.add("mixed_script")
    if max_bytes is not None and len(s.encode("utf-8")) > max_bytes:
        out.add("too_long")
    return out


def clean(s):
    """保存する形にする。見えない文字と制御文字を除き、前後の空白を取り、NFC にする。

    NFKC は使わない（①・㈱・x² などの見た目と意味が変わるため）。
    """
    t = "".join(c for c in s if unicodedata.category(c) not in ("Cf", "Cc"))
    return unicodedata.normalize("NFC", t.strip())


def truncate_utf8(s, max_bytes):
    """UTF-8 で max_bytes バイト以内になるように、文字の途中で切らずに短くする。

    切ったところの次の文字が、結合する文字（種類 Mn・Mc・Me）か、ゼロ幅接合子（U+200D）なら、
    その前の文字ごと落とす（「カ」＋「゛」を「カ」だけにしない）。
    """
    out = []
    used = 0
    for c in s:
        n = len(c.encode("utf-8"))
        if used + n > max_bytes:
            break
        out.append(c)
        used += n
    else:
        return s

    def joins(ch):
        return unicodedata.category(ch) in ("Mn", "Mc", "Me") or ch == "\u200d"

    # 切れ目の次が結合する文字か、切れ目の前がゼロ幅接合子なら、安全な切れ目まで戻る
    while out and (joins(s[len(out)]) or out[-1] == "\u200d"):
        out.pop()
    return "".join(out)
