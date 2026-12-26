"""データの量を変えて、小さな GPT の「覚えすぎ（過学習）」を測る。教材の図のための実験（5分ほど）。

    .venv/bin/python 2-materials/answers/advanced/aiml/A01-AIML-008/experiment/exp_data.py
"""

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from exp_gpt import DATA, VOCAB, bpe, run  # noqa: E402


def main() -> None:
    tr = (DATA / "train.txt").read_text(encoding="utf-8")
    te = (DATA / "test.txt").read_text(encoding="utf-8")
    tok = bpe.BPE()
    tok.train(tr, VOCAB)
    a, b = np.array(tok.encode(tr)), np.array(tok.encode(te))
    cfg = dict(vocab=VOCAB, ctx=64, d=64, n_heads=4, n_layers=2)
    out = []
    for frac in (0.25, 0.5, 1.0):
        part = a[: int(len(a) * frac)]
        _, r = run(part, b, tok, cfg, 2000)
        r["tokens"] = len(part)
        out.append(r)
    (HERE / "data.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
