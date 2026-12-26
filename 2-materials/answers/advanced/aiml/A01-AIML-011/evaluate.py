"""問い合わせ係の答えを採点し、点数の確かさを測る（A01-AIML-011-H1 の模範解答）。"""

import csv
import re

import numpy as np

REFUSAL = "資料には書かれていません"


def load_items(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def citations(answer):
    """答えの中の [id] を、出てきた順に返す。"""
    return re.findall(r"\[([^\[\]]+)\]", answer)


def grade(answer, item):
    """1つの答えを採点する。

    答えのある質問：答え（answer の欄）の文字を含み、かつ正解の資料の [id] を出典にしていれば正解。
    答えのない質問（type が none）：「資料には書かれていません」と答えていれば正解。
    """
    refused = REFUSAL in answer
    if item["type"] == "none":
        return {"correct": refused, "cited": None, "refused": refused}
    gold = set(item["doc"].split("|"))
    cited = any(c.split("#")[0] in gold for c in citations(answer))
    return {"correct": item["answer"] in answer and cited, "cited": cited, "refused": refused}


def run(answer_fn, items):
    """全部の質問に answer_fn で答えさせ、採点した結果のリストを返す。"""
    out = []
    for item in items:
        answer = answer_fn(item["question"])
        out.append({"id": item["id"], "type": item["type"], "question": item["question"],
                    "answer": answer, **grade(answer, item)})
    return out


def accuracy(records, type=None):
    """正解の割合。type を渡したら、その種類の質問だけで求める。"""
    rs = [r for r in records if type is None or r["type"] == type]
    return sum(r["correct"] for r in rs) / len(rs)


def bootstrap_ci(values, n=2000, level=0.95, seed=0):
    """values（0と1など）を、元と同じ数だけ「戻して引き直す」ことを n 回くり返し、平均の範囲を返す。"""
    v = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    means = v[rng.integers(0, len(v), size=(n, len(v)))].mean(axis=1)
    a = (1 - level) / 2
    return float(np.quantile(means, a)), float(np.quantile(means, 1 - a))


def compare(a, b, n=2000, seed=0):
    """同じ質問への2つの版の結果 a・b を比べる（id で組にする）。

    better：b だけ正解、worse：a だけ正解、same：同じ。diff は b − a の正解率の差、ci はその範囲。
    """
    by_id = {r["id"]: r for r in a}
    pairs = [(by_id[r["id"]]["correct"], r["correct"]) for r in b]
    d = np.array([int(y) - int(x) for x, y in pairs])
    return {"better": int((d > 0).sum()), "worse": int((d < 0).sum()), "same": int((d == 0).sum()),
            "diff": float(d.mean()), "ci": bootstrap_ci(d, n, seed=seed)}
