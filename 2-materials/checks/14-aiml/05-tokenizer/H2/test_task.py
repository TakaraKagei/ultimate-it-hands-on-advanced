"""A01-AIML-005-H2 のチェック内容。トークナイザは、このテストの中に用意した小さなものを使う。"""

import types

from helpers import load


def tokenizer():
    """「の」（e3 81 ae）だけを1つにまとめ、「珈」（e7 8f 88）は e7 8f と 88 に分けるトークナイザ。"""
    vocab = {i: bytes([i]) for i in range(256)}
    vocab[256] = b"\xe3\x81"
    vocab[257] = b"\xe3\x81\xae"
    vocab[258] = b"\xe7\x8f"
    table = {"の": [257], "珈": [258, 0x88], "A": [65], "B": [66]}

    def encode(text):
        out = []
        for ch in text:
            out.extend(table.get(ch, list(ch.encode())))
        return out

    return types.SimpleNamespace(vocab=vocab, encode=encode)


def test_1_読めるトークンは文字で():
    m = load("tokviz")
    assert m.pieces(tokenizer(), "AのB") == ["A", "の", "B"]


def test_2_読めないトークンは16進数で():
    m = load("tokviz")
    got = m.pieces(tokenizer(), "珈")
    assert got == ["<e7 8f>", "<88>"], f"文字の途中で切れたトークンは ['<e7 8f>', '<88>'] のように表すはずですが、{got} でした"


def test_3_数を数える():
    m = load("tokviz")
    s = m.stats(tokenizer(), "AのB珈")
    want = {"chars": 4, "bytes": 8, "tokens": 5}
    for k, v in want.items():
        assert s.get(k) == v, f"{k} は {v} のはずですが、{s.get(k)} でした"
    assert abs(s["chars_per_token"] - 0.8) < 1e-9 and abs(s["bytes_per_token"] - 1.6) < 1e-9, \
        f"1トークンあたり、文字は 0.8、バイトは 1.6 のはずですが、{s['chars_per_token']}, {s['bytes_per_token']} でした"


def test_4_空の文字列():
    m = load("tokviz")
    s = m.stats(tokenizer(), "")
    assert s["tokens"] == 0 and s["chars_per_token"] == 0, "空の文字列でも、0で割らずに 0 を返そう"
