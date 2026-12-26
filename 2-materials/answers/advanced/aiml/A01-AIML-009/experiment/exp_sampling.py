"""14章08の小さな GPT で、温度・top-k・top-p を変えて文を作り、測る。教材の図のための実験（3分ほど）。

    .venv/bin/python 2-materials/answers/advanced/aiml/A01-AIML-009/experiment/exp_sampling.py
"""

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
AIML = HERE.parents[1]
sys.path[:0] = [str(HERE.parent), str(AIML / "A01-AIML-008"), str(ROOT / "1-workspace/14-aiml/08-tiny-gpt"), str(AIML / "A01-AIML-005")]
import bpe  # noqa: E402
import gpt  # noqa: E402
import measure  # noqa: E402
import sampling  # noqa: E402
import train  # noqa: E402

DATA = ROOT / "1-workspace/14-aiml/05-tokenizer/data"
PROMPT = "このレッスンでは、"
DIST_PROMPT = "ファイルを作って、コードを"
N_NEW, N_SAMPLES = 50, 8


def main() -> None:
    tr = (DATA / "train.txt").read_text(encoding="utf-8")
    te = (DATA / "test.txt").read_text(encoding="utf-8")
    tok = bpe.BPE()
    tok.train(tr, 512)
    a, b = np.array(tok.encode(tr)), np.array(tok.encode(te))
    cfg = dict(vocab=512, ctx=64, d=64, n_heads=4, n_layers=2)
    P, history = train.train(a, cfg, steps=500, eval_data=b, eval_every=100)
    print("trained", history[-1], flush=True)

    def next_logits(ids):
        logits, _ = gpt.forward(P, cfg, np.array([ids[-cfg["ctx"]:]]))
        return logits.data[0, -1]

    prompt = tok.encode(PROMPT)
    settings = [{"temperature": t} for t in (0, 0.3, 0.5, 0.7, 1.0, 1.3, 1.6, 2.0)]
    settings += [{"k": k} for k in (3, 10, 40)]
    settings += [{"threshold": p} for p in (0.5, 0.8, 0.95)]
    results = []
    for opt in settings:
        seqs = [measure.generate(next_logits, prompt, N_NEW, np.random.default_rng(s), **opt) for s in range(N_SAMPLES)]
        new = [s[len(prompt):] for s in seqs]
        texts = [tok.decode(s) for s in seqs]
        broken = float(np.mean([t.count("\ufffd") / max(1, len(t)) for t in texts]))
        r = {"options": opt,
             "distinct2": measure.distinct_n(new, 2),
             "repeat4": float(np.mean([measure.repeat_rate(s, 4) for s in new])),
             "logprob": float(np.mean([measure.avg_logprob(next_logits, s, len(prompt)) for s in seqs])),
             "broken": broken, "texts": texts[:3]}
        results.append(r)
        print(opt, {k: round(v, 3) for k, v in r.items() if isinstance(v, float)}, repr(texts[0][:60]), flush=True)

    # 1つの位置の確率：温度で形が変わる様子
    z = next_logits(tok.encode(DIST_PROMPT))
    top = np.argsort(-z)[:12]
    dist = {str(t): sampling.probs(z, t)[top].tolist() for t in (0.5, 1.0, 2.0)}
    def label(i):
        t = tok.decode([int(i)])
        return t if "\ufffd" not in t else "<" + " ".join(f"{x:02x}" for x in tok.vocab[int(i)]) + ">"

    pieces = [label(i) for i in top]
    out = {"prompt": PROMPT, "dist_prompt": DIST_PROMPT, "history": history, "results": results,
           "dist": {"pieces": pieces, "probs": dist,
                    "top_p_0.5": int(np.count_nonzero(sampling.top_p(sampling.probs(z), 0.5))),
                    "top_p_0.8": int(np.count_nonzero(sampling.top_p(sampling.probs(z), 0.8))),
                    "top_p_0.95": int(np.count_nonzero(sampling.top_p(sampling.probs(z), 0.95)))}}
    (HERE / "sampling.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
