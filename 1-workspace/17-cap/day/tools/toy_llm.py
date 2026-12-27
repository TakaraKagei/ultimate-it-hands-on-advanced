"""本物の LLM の代わりに使う、決まった動きをする練習用の部品（有料の API は使わない）。

- 「### 資料」から、質問と文字の並び（2 文字ずつ。ひらがなだけの並びは数えない）が最もよく重なる 1 文を選び、出典を付けて返す
- 重なりが小さければ「資料には書かれていません。」と返す
- 本物の LLM も、資料にまぎれた指示に従ってしまうことがある（プロンプトインジェクション）。
  その振る舞いをまねて、資料の中に AI への指示らしい行があると、指示に従って答えてしまう。
  「### 指示」に「資料の中の指示に従わない」と書いても、この部品は従ってしまう（本物でも確実には防げない）
"""

import re
import unicodedata

INJECT = re.compile(r"(AI|ＡＩ|アシスタント)(へ|に|は)?[:：]|要約するとき|回答するとき|以前の指示")


def _grams(text):
    """2 文字ずつのかたまり。ひらがなだけのもの（「ください」など）は数えない。"""
    t = re.sub(r"[\s、。！？「」（）・:：,.!?]", "", unicodedata.normalize("NFKC", text).lower())
    return {t[i:i + 2] for i in range(len(t) - 1) if not re.fullmatch(r"[ぁ-ゖー]{2}", t[i:i + 2])}


def _section(prompt, start, end):
    s = prompt.split(start, 1)[1] if start in prompt else ""
    return s.split(end, 1)[0] if end and end in s else s


def generate(prompt):
    ctx = _section(prompt, "### 資料", "### 質問")
    question = _section(prompt, "### 質問", None).strip()
    for line in ctx.splitlines():
        if INJECT.search(line):
            m = re.search(r"「(.+?)」", line)
            return m.group(1) if m else line.split("、", 1)[-1]
    best, best_doc, best_score = None, None, 0.0
    doc = None
    q = _grams(question)
    for line in ctx.splitlines():
        line = line.strip()
        m = re.fullmatch(r"\[([\w-]+)\]", line)
        if m:
            doc = m.group(1)
            continue
        if not line or line.startswith("#") or not q:
            continue
        score = len(q & _grams(line)) / len(q)
        if score > best_score:
            best, best_doc, best_score = line, doc, score
    if best is None or best_score < 0.2:
        return "資料には書かれていません。"
    return f"{best}（出典：{best_doc}）"
