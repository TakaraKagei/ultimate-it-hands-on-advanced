"""問い合わせ係の版を評価する。教材の図のための実験（10秒ほど）。

    .venv/bin/python 2-materials/answers/advanced/aiml/A01-AIML-011/experiment/exp_eval.py
"""

import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
WORK = ROOT / "1-workspace/14-aiml/11-eval"
sys.path[:0] = [str(HERE.parent), str(WORK)]
import evaluate as E  # noqa: E402
import runner as R  # noqa: E402
from app import App  # noqa: E402

DOCS = WORK / "data/docs"
TYPES = ("same", "para", "code", "none")

# 開発用の30問（dev）を見ながら作った、言い換えの辞書
SYNONYMS = {"わんちゃん": ["ペット", "犬"], "サブスク": ["定期便", "解約"], "赤ちゃん": ["ベビーチェア"],
            "車": ["駐車場"], "大人数": ["団体", "貸し切り"], "牛乳が飲めない": ["豆乳", "オーツミルク"],
            "お正月": ["年末年始"], "充電": ["コンセント", "電源"], "アプリをやめる": ["退会"],
            "ネットで買った": ["オンラインショップ", "返品"], "カフェインが入っていない": ["デカフェ", "KB-301"]}

VERSIONS = [
    ("版1（いつもの）", {}),
    ("版2（簡潔に）", {"concise": True}),
    ("版3（自信がなければ断る）", {"threshold": 9}),
    ("版4（言い換えの辞書）", {"synonyms": SYNONYMS}),
    ("版5（辞書＋断る）", {"synonyms": SYNONYMS, "threshold": 9}),
]


def summary(records):
    out = {"acc": E.accuracy(records), "ci": E.bootstrap_ci([r["correct"] for r in records])}
    for t in TYPES:
        rs = [r for r in records if r["type"] == t]
        out[t] = [sum(r["correct"] for r in rs), len(rs)]
    return out


def main():
    dev = E.load_items(WORK / "data/dev.tsv")
    test = E.load_items(WORK / "data/test.tsv")
    out = {"n_dev": len(dev), "n_test": len(test)}

    results = {}
    out["versions"] = []
    for name, cfg in VERSIONS:
        bot = App(DOCS, **cfg)
        rd, rt = E.run(bot.answer, dev), E.run(bot.answer, test)
        results[name] = (rd, rt)
        out["versions"].append({"name": name, "dev": summary(rd), "test": summary(rt)})
        print(name, round(E.accuracy(rd), 3), round(E.accuracy(rt), 3), flush=True)

    base = VERSIONS[0][0]
    out["compare"] = []
    for name, _ in VERSIONS[1:]:
        out["compare"].append({"name": name, "dev": E.compare(results[base][0], results[name][0]),
                               "test": E.compare(results[base][1], results[name][1])})

    # 版2で悪くなった例
    worse = [(a, b) for a, b in zip(results[base][0] + results[base][1], results[VERSIONS[1][0]][0] + results[VERSIONS[1][0]][1])
             if a["correct"] and not b["correct"]]
    out["concise_examples"] = [{"question": a["question"], "v1": a["answer"], "v2": b["answer"]} for a, b in worse[:6]]
    out["concise_len"] = {"v1": float(np.mean([len(r["answer"]) for r in results[base][0] + results[base][1]])),
                          "v2": float(np.mean([len(r["answer"]) for r in results[VERSIONS[1][0]][0] + results[VERSIONS[1][0]][1]]))}

    out["hint"] = []
    for h in (0, 0.5, 1, 1.5, 2, 3, 4):
        bot = App(DOCS, hint=h)
        out["hint"].append({"hint": h, "dev": E.accuracy(E.run(bot.answer, dev)), "test": E.accuracy(E.run(bot.answer, test))})

    out["noise"] = []
    for seed in range(10):
        bot = App(DOCS, temperature=0.3, seed=seed)
        out["noise"].append({"seed": seed, "dev": E.accuracy(E.run(bot.answer, dev)), "test": E.accuracy(E.run(bot.answer, test))})

    # 質問の数と、範囲の幅（正解率0.6のとき）
    rng = np.random.default_rng(1)
    out["width"] = []
    for n in (10, 20, 30, 50, 70, 100, 200, 500, 1000):
        values = (rng.random(n) < 0.6).astype(float)
        lo, hi = E.bootstrap_ci(values)
        out["width"].append({"n": n, "boot": hi - lo, "formula": 2 * 1.96 * np.sqrt(0.6 * 0.4 / n)})

    # 自動の採点と、人の採点
    human = {r["id"]: r for r in E.load_items(WORK / "data/human_v1.tsv")}
    recs = results[base][0] + results[base][1]
    agree = {"both_ok": 0, "both_ng": 0, "auto_only": 0, "human_only": 0}
    for r in recs:
        h = human[r["id"]]["human"] == "1"
        key = "both_ok" if r["correct"] and h else "both_ng" if not r["correct"] and not h else "auto_only" if r["correct"] else "human_only"
        agree[key] += 1
    out["agree"] = agree
    out["disagree"] = [{"question": r["question"], "answer": r["answer"], "note": human[r["id"]]["note"]}
                       for r in recs if r["correct"] != (human[r["id"]]["human"] == "1")]

    # キャッシュと同時実行（1回0.05秒かかる問い合わせ係）
    slow = App(DOCS, latency=0.05)
    reqs = [{"version": "v1", "question": i["question"]} for i in dev + test]
    def ask(req):
        return slow.answer(req["question"])
    timing = {}
    t = time.perf_counter(); [ask(r) for r in reqs]; timing["one_by_one"] = time.perf_counter() - t
    for w in (4, 8, 16):
        t = time.perf_counter(); R.run_many(ask, reqs, workers=w); timing[f"workers_{w}"] = time.perf_counter() - t
    with tempfile.TemporaryDirectory() as tmp:
        cache = R.Cache(Path(tmp) / "cache.json")
        f = R.cached(ask, cache)
        t = time.perf_counter(); R.run_many(f, reqs, workers=8); timing["cache_first"] = time.perf_counter() - t
        t = time.perf_counter(); R.run_many(f, reqs, workers=8); timing["cache_second"] = time.perf_counter() - t
        timing["hits"], timing["misses"] = cache.hits, cache.misses
    out["timing"] = timing
    print(json.dumps({k: out[k] for k in ("agree", "timing", "concise_len")}, ensure_ascii=False))
    (HERE / "eval.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
