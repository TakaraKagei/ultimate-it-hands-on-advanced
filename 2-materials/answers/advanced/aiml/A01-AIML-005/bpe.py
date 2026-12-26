"""バイト単位のBPE（Byte Pair Encoding）トークナイザ（A01-AIML-005-H1 の模範解答）。

文字列をUTF-8のバイト列にし、「いちばんよく隣り合うバイトの組」を1つのトークンにまとめる、をくり返す。
"""

import re
from collections import Counter

# 文字の種類（漢字・ひらがな・カタカナ・英字・数字・空白・記号）が変わるところで、先に切っておく。
# この切れ目をまたいでは、まとめない。
PATTERN = re.compile(
    r" ?[A-Za-z]+| ?[0-9]+|[\u3041-\u3096]+|[\u30a1-\u30fa\u30fc]+|[\u4e00-\u9fff\u3005]+|\s+"
    r"|[^\sA-Za-z0-9\u3041-\u3096\u30a1-\u30fa\u30fc\u4e00-\u9fff\u3005]+"
)


def pretokenize(text: str) -> list[str]:
    """文字の種類が変わるところで切る。つなげると元の文字列に戻る。"""
    return PATTERN.findall(text)


def merge(ids: list[int], pair: tuple[int, int], new_id: int) -> list[int]:
    """ids の中で pair が隣り合うところを、左から順に new_id に置きかえる（重ならないように）。"""
    out = []
    i = 0
    while i < len(ids):
        if i + 1 < len(ids) and (ids[i], ids[i + 1]) == pair:
            out.append(new_id)
            i += 2
        else:
            out.append(ids[i])
            i += 1
    return out


class BPE:
    def __init__(self) -> None:
        self.merges: dict[tuple[int, int], int] = {}            # (a, b) → 新しいトークンの番号
        self.vocab: dict[int, bytes] = {i: bytes([i]) for i in range(256)}

    def train(self, text: str, vocab_size: int) -> None:
        """語彙が vocab_size 個になるまで、いちばん多いペアをまとめる。"""
        words = [[list(w.encode("utf-8")), c] for w, c in Counter(pretokenize(text)).items()]
        for new_id in range(256, vocab_size):
            pairs: Counter[tuple[int, int]] = Counter()
            for ids, c in words:
                for pair in zip(ids, ids[1:]):
                    pairs[pair] += c
            if not pairs:
                break
            best = min(pairs, key=lambda p: (-pairs[p], p))    # 回数が同じなら、番号が小さい組
            self.merges[best] = new_id
            self.vocab[new_id] = self.vocab[best[0]] + self.vocab[best[1]]
            for w in words:
                w[0] = merge(w[0], best, new_id)

    def encode(self, text: str) -> list[int]:
        out: list[int] = []
        for chunk in pretokenize(text):
            ids = list(chunk.encode("utf-8"))
            while len(ids) >= 2:
                # 学習で先に作った（番号が小さい）まとめ方から使う
                pair = min(zip(ids, ids[1:]), key=lambda p: self.merges.get(p, float("inf")))
                if pair not in self.merges:
                    break
                ids = merge(ids, pair, self.merges[pair])
            out.extend(ids)
        return out

    def decode(self, ids: list[int]) -> str:
        return b"".join(self.vocab[i] for i in ids).decode("utf-8", errors="replace")
