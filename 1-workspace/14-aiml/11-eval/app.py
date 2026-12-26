"""こもれび珈琲の「問い合わせ係」（14章11で評価する対象。最初からあるファイル）。

本物のLLMを呼ぶと、お金がかかり、答えも毎回少し変わります。このレッスンでは代わりに、
手元で動く「答え係」を使います。14章10と同じように資料を探し、見つけた切れ端から、
質問にいちばん合う文を選んで、出典の [id] を付けて返します。

    from app import App
    bot = App("data/docs")                       # いつもの設定（版1）
    print(bot.answer("本店の定休日は何曜日ですか？"))
    bot2 = App("data/docs", concise=True)        # 「簡潔に答えて」と指示した版

設定（キーワード引数）：
    size, overlap   切れ端の長さと重なり（文字）
    k               探して渡す切れ端の数
    concise         True なら、合う文の上位3つのうち、いちばん短い文だけを答える
    threshold       いちばん上の切れ端の点数がこれより低ければ「資料には書かれていません。」と答える
    hint            「いくら？」なら「〜円」の入った文、のように、質問の種類に合う文を選ぶ強さ
    synonyms        {言葉: [言い換え, ...]}。質問に言葉があれば、言い換えも足してから探す
    temperature     0 なら毎回同じ答え。0 より大きいと、文の選び方に揺らぎが入る（本物のLLMのように）
    seed            temperature > 0 のときの乱数の種
    latency         1回の答えにかかる時間（秒）。本物のAPIの待ち時間のまね
"""

import math
import re
import time
import unicodedata
import zlib
from collections import Counter
from pathlib import Path

import numpy as np

REFUSAL = "資料には書かれていません。"

BONUS = 2.5
# 質問の言葉 → 答えの文にあってほしい形（「いくら？」なら「〜円」の入った文を選びやすくする）
WANTS = [
    (r"いくら|値段|料金|参加費|時給|手数料|送料|お金", r"\d[\d,]*円|無料"),
    (r"何曜日", r"曜日"),
    (r"いつ|何時|何日|期限|まで|どのくらい|どれくらい", r"\d+(時|日|か月|週間|年)|年間|曜日"),
    (r"どこ", r"(に|で)(印刷|あります|届|書)"),
    (r"ありますか|できますか|いいですか|大丈夫|使えますか|もらえますか", r"できます|あります|使えます|ません|限り"),
]


def bigrams(text):
    s = "".join(unicodedata.normalize("NFKC", text).lower().split())
    return [s[i:i + 2] for i in range(len(s) - 1)]


def sentences(text):
    """見出し（# で始まる行）を除き、。と改行で文に分ける。(文, 始まりの位置, 終わりの位置) のリストを返す。"""
    out = []
    for m in re.finditer(r"^- .+$|[^。\n]+。?", text, flags=re.M):   # 箇条書きの行は、1行で1つの文
        sent = m.group().strip()
        if len(sent) > 1 and not sent.startswith("#"):
            out.append((sent.lstrip("-").strip(), m.start(), m.end()))
    return out


class App:
    def __init__(self, folder, *, size=200, overlap=50, k=3, concise=False, threshold=None,
                 hint=1.0, synonyms=None, temperature=0.0, seed=0, latency=0.0):
        self.k, self.concise, self.threshold, self.hint = k, concise, threshold, hint
        self.synonyms = synonyms or {}
        self.temperature, self.seed, self.latency = temperature, seed, latency
        self.chunks, self.sents = [], {}
        for p in sorted(Path(folder).glob("*.md")):
            text, step, start, n = p.read_text(encoding="utf-8"), size - overlap, 0, 0
            self.sents[p.stem] = sentences(text)
            while True:
                self.chunks.append({"id": f"{p.stem}#{n}", "doc": p.stem, "text": text[start:start + size],
                                    "start": start, "end": start + size})
                if start + size >= len(text):
                    break
                start, n = start + step, n + 1
        self.tf = [Counter(bigrams(c["text"])) for c in self.chunks]
        self.len = np.array([sum(t.values()) for t in self.tf], dtype=float)
        df = Counter(g for t in self.tf for g in t)
        n = len(self.chunks)
        self.idf = {g: math.log((n - d + 0.5) / (d + 0.5) + 1) for g, d in df.items()}

    def expand(self, question):
        extra = [w for key, words in self.synonyms.items() if key in question for w in words]
        return question + " " + " ".join(extra) if extra else question

    def scores(self, query):
        out = np.zeros(len(self.chunks))
        norm = 1.5 * (0.25 + 0.75 * self.len / self.len.mean())
        for g in set(bigrams(query)):
            if g in self.idf:
                f = np.array([t.get(g, 0) for t in self.tf], dtype=float)
                out += self.idf[g] * f * 2.5 / (f + norm)
        return out

    def answer(self, question):
        if self.latency:
            time.sleep(self.latency)
        query = self.expand(question)
        s = self.scores(query)
        order = np.argsort(-s, kind="stable")[: self.k]
        if self.threshold is not None and s[order[0]] < self.threshold:
            return REFUSAL
        q = set(bigrams(query))
        cands = []
        for rank, i in enumerate(order):
            c = self.chunks[i]
            for sent, a, b in self.sents[c["doc"]]:
                if b <= c["start"] or a >= c["end"]:      # この切れ端と重ならない文
                    continue
                g = set(bigrams(sent))
                score = sum(self.idf.get(x, 0) for x in q & g) / math.sqrt(len(g) + 4) - 0.05 * rank
                score += sum(self.hint for ask, want in WANTS if re.search(ask, question) and re.search(want, sent))
                cands.append((score, sent, c["id"]))
        if not cands:
            return REFUSAL
        best = {}
        for cand in cands:                                  # 同じ文は、点の高いほうだけ残す
            if cand[1] not in best or cand[0] > best[cand[1]][0]:
                best[cand[1]] = cand
        cands = sorted(best.values(), key=lambda c: -c[0])
        if self.concise:
            cands = sorted(cands[:3], key=lambda c: len(c[1]))
        if self.temperature > 0:
            rng = np.random.default_rng([self.seed, zlib.crc32(question.encode())])
            z = np.array([c[0] for c in cands]) / self.temperature
            p = np.exp(z - z.max())
            pick = cands[rng.choice(len(cands), p=p / p.sum())]
        else:
            pick = cands[0]
        return f"{pick[1]} [{pick[2]}]"
