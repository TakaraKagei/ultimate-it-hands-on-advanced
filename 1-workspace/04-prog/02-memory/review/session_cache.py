"""山田さんの「会員の行動の集計」（毎日動かしていると、だんだん遅く重くなる、と言われている）。

山田さんのメモ：
- Python にはガベージコレクションがあるので、メモリがもれることはない
- 念のため、1000行ごとに gc.collect() を呼んで、メモリを空けている
- 会員とその訪問は、お互いに行き来できるように、両方から参照を持たせた
"""

import gc
import json

SEEN = {}          # 一度見たリクエストは、あとで調べられるように全部とっておく


class Member:
    def __init__(self, mid):
        self.mid = mid
        self.visits = []


class Visit:
    def __init__(self, member, row):
        self.member = member          # 訪問 → 会員
        self.row = row
        member.visits.append(self)    # 会員 → 訪問


def run(lines):
    members = {}
    for i, line in enumerate(lines):
        row = json.loads(line)
        SEEN[(row["t"], row["member"], i)] = row
        m = members.setdefault(row["member"], Member(row["member"]))
        Visit(m, row)
        if i % 1000 == 0:
            gc.collect()
    return {mid: len(m.visits) for mid, m in members.items()}
