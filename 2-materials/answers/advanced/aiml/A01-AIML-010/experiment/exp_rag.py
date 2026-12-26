"""RAG の検索を測る。教材の図のための実験（数秒）。

    .venv/bin/python 2-materials/answers/advanced/aiml/A01-AIML-010/experiment/exp_rag.py
"""

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
sys.path.insert(0, str(HERE.parent))
import hybrid  # noqa: E402
import search  # noqa: E402

DATA = ROOT / "1-workspace/14-aiml/10-rag/data"
TYPES = ("same", "para", "code")


def chunks_of(docs, size):
    return [c for d, t in docs.items() for c in search.chunk(d, t, size, size // 4)]


def searchers(ch):
    bm = search.BM25(ch)
    lsa = hybrid.LSA(ch, 64)
    return {"BM25": bm, "LSA": lsa, "Hybrid": hybrid.Hybrid([bm, lsa])}


def by_type(s, qs, k):
    out = {t: search.recall_at_k(s.search, [q for q in qs if q["type"] == t], k) for t in TYPES}
    out["all"] = search.recall_at_k(s.search, qs, k)
    return out


def main() -> None:
    docs = search.load_docs(DATA / "docs")
    qs = search.load_questions(DATA / "questions.tsv")
    out = {"n_docs": len(docs), "doc_chars": sum(len(t) for t in docs.values()),
           "n_questions": {t: sum(q["type"] == t for q in qs) for t in TYPES + ("none",)}}

    sizes = []
    for size in (50, 100, 200, 400):
        ch = chunks_of(docs, size)
        row = {"size": size, "chunks": len(ch)}
        for name, s in searchers(ch).items():
            row[name] = by_type(s, qs, 3)
        row["prompt_chars"] = float(np.mean([len(hybrid.build_prompt(q["question"], row_s.search(q["question"], 3)))
                                             for q in qs for row_s in [search.BM25(ch)]]))
        sizes.append(row)
        print(size, len(ch), {n: round(row[n]["all"], 3) for n in ("BM25", "LSA", "Hybrid")}, round(row["prompt_chars"]), flush=True)
    out["sizes"] = sizes

    ch = chunks_of(docs, 200)
    S = searchers(ch)
    out["ks"] = []
    for k in (1, 2, 3, 5, 10):
        out["ks"].append({"k": k, "BM25": search.recall_at_k(S["BM25"].search, qs, k),
                          "LSA": search.recall_at_k(S["LSA"].search, qs, k),
                          "prompt_chars": float(np.mean([len(hybrid.build_prompt(q["question"], S["BM25"].search(q["question"], k))) for q in qs]))})
    out["dims"] = [{"dim": d, "recall": search.recall_at_k(hybrid.LSA(ch, d).search, qs, 3)} for d in (4, 8, 16, 32, 64, 128)]

    per_q = []
    for q in qs:
        rb, rl = S["BM25"].search(q["question"], 3), S["LSA"].search(q["question"], 3)
        per_q.append({"id": q["id"], "type": q["type"], "question": q["question"],
                      "bm25_hit": search.hit(rb, q) if q["type"] != "none" else None,
                      "lsa_hit": search.hit(rl, q) if q["type"] != "none" else None,
                      "bm25_top": rb[0][1], "lsa_top": rl[0][1], "bm25_ids": [c["id"] for c, _ in rb]})
    out["per_question"] = per_q
    ex = next(q for q in qs if q["id"] == "q02")
    out["example_prompt"] = hybrid.build_prompt(ex["question"], S["BM25"].search(ex["question"], 2))
    (HERE / "rag.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in per_q:
        print(r["id"], r["type"], r["bm25_hit"], r["lsa_hit"], round(r["bm25_top"], 2), r["question"])


if __name__ == "__main__":
    main()
