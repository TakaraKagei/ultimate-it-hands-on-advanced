"""後輩の山田さんが書いたBPEトークナイザ（A01-AIML-005-R1 で調べる対象）。

「学習もできたし、encode もできた。decode すると、たまに文字が化けたり、最後の文字が消えたりする」とのこと。
"""

import re
from collections import Counter

PATTERN = re.compile(
    r" ?[A-Za-z]+| ?[0-9]+|[\u3041-\u3096]+|[\u30a1-\u30fa\u30fc]+|[\u4e00-\u9fff\u3005]+|\s+"
    r"|[^\sA-Za-z0-9\u3041-\u3096\u30a1-\u30fa\u30fc\u4e00-\u9fff\u3005]+"
)


def pretokenize(text):
    return PATTERN.findall(text)


def merge(ids, pair, new_id):
    out = []
    i = 0
    while i < len(ids) - 1:
        if (ids[i], ids[i + 1]) == pair:
            out.append(new_id)
            i += 2
        else:
            out.append(ids[i])
            i += 1
    return out


class BPE:
    def __init__(self):
        self.merges = {}
        self.vocab = {i: bytes([i]) for i in range(256)}

    def train(self, text, vocab_size):
        words = [[list(w.encode("utf-8")), c] for w, c in Counter(pretokenize(text)).items()]
        for new_id in range(256, vocab_size):
            pairs = Counter()
            for ids, c in words:
                for pair in zip(ids, ids[1:]):
                    pairs[pair] += c
            if not pairs:
                break
            best = min(pairs, key=lambda p: (-pairs[p], p))
            self.merges[best] = new_id
            self.vocab[new_id] = self.vocab[best[0]] + self.vocab[best[1]]
            for w in words:
                w[0] = merge(w[0], best, new_id)

    def encode(self, text):
        out = []
        for chunk in pretokenize(text):
            ids = list(chunk.encode("utf-8"))
            while len(ids) >= 2:
                pair = min(zip(ids, ids[1:]), key=lambda p: self.merges.get(p, float("inf")))
                if pair not in self.merges:
                    break
                ids = merge(ids, pair, self.merges[pair])
            out.extend(ids)
        return out

    def decode(self, ids):
        return "".join(self.vocab[i].decode("utf-8", errors="replace") for i in ids)
