"""トークンの切れ目を見る道具（A01-AIML-005-H2 の模範解答）。"""


def pieces(bpe, text: str) -> list[str]:
    """トークン1つずつの中身を文字列で返す。文字の途中で切れていて読めないものは、<e7 8f> のように16進数で表す。"""
    out = []
    for i in bpe.encode(text):
        b = bpe.vocab[i]
        try:
            out.append(b.decode("utf-8"))
        except UnicodeDecodeError:
            out.append("<" + b.hex(" ") + ">")
    return out


def stats(bpe, text: str) -> dict:
    """文字数・バイト数・トークン数と、1トークンあたりの文字数・バイト数を返す。"""
    n = len(bpe.encode(text))
    chars, nbytes = len(text), len(text.encode("utf-8"))
    return {"chars": chars, "bytes": nbytes, "tokens": n,
            "chars_per_token": chars / n if n else 0.0, "bytes_per_token": nbytes / n if n else 0.0}
