"""A01-AIML-005-H1 のチェック内容。"""

from helpers import TARGET, load

TEXT = "こもれび珈琲の朝のピークは、1秒に8件の注文が来ます。Komorebi Day は 10x！🍵\n次の行です。"


def test_1_事前分割():
    m = load("bpe")
    chunks = m.pretokenize(TEXT)
    assert "".join(chunks) == TEXT, "pretokenize の結果をつなげると、元の文字列に戻るはずです"
    for want in ["こもれび", "珈琲", "ピーク", " Day", " 10"]:
        assert want in chunks, f"「{want}」は1つのかたまりになるはずです：{chunks}"


def test_2_ペアの置きかえ():
    m = load("bpe")
    assert m.merge([1, 2, 3, 1, 2], (1, 2), 9) == [9, 3, 9]
    assert m.merge([5, 5, 5], (5, 5), 7) == [7, 5], "重なる組は、左から順に置きかえよう（5, 5, 5 → 7, 5）"
    assert m.merge([1, 2, 3], (2, 3), 9) == [1, 9]
    assert m.merge([1, 2, 3], (1, 2), 9) == [9, 3], "最後の要素を落とさないようにしよう"
    assert m.merge([4], (1, 2), 9) == [4]


def test_3_学習でまとめる組():
    m = load("bpe")
    t = m.BPE()
    t.train("aaabdaaabac", 256 + 3)
    want = {(97, 97): 256, (97, 98): 257, (256, 257): 258}
    assert t.merges == want, f"まとめる組は {want} のはずですが、{t.merges} でした（回数が同じときは、番号が小さい組）"
    assert t.vocab[258] == b"aaab", f"258番のトークンの中身は b'aaab' のはずですが、{t.vocab.get(258)} でした"


def test_4_まとめる組がなくなったら止まる():
    m = load("bpe")
    t = m.BPE()
    t.train("ab", 256 + 10)
    assert t.merges == {(97, 98): 256}, f"「ab」からは1つしかまとめられないはずです：{t.merges}"


def test_5_学習した順にまとめる():
    m = load("bpe")
    t = m.BPE()
    t.train("aaabdaaabac", 256 + 3)
    assert t.encode("aaab") == [258], f"「aaab」は [258] のはずですが、{t.encode('aaab')} でした"
    assert t.encode("aaac") == [256, 97, 99], f"「aaac」は [256, 97, 99] のはずですが、{t.encode('aaac')} でした"


def test_6_元に戻る():
    m = load("bpe")
    text = (TARGET / "data" / "train.txt").read_text(encoding="utf-8")[:6000]
    t = m.BPE()
    t.train(text, 256 + 150)
    assert len(t.vocab) == 256 + 150, f"語彙は 406 個のはずですが、{len(t.vocab)} 個でした"
    for s in [TEXT, "珈琲", "🍵☕", "", "a", text[:500]]:
        ids = t.encode(s)
        assert t.decode(ids) == s, f"decode(encode(s)) が元に戻りません：{s[:20]!r}"
    n = len(t.encode(text))
    assert n < len(text.encode("utf-8")) * 0.6, f"学習した文章は、バイト数の6割より少ないトークンになるはずですが、{n} 個でした"
