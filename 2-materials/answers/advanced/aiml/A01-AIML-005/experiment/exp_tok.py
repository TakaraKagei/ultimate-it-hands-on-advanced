"""トークナイザの実験。教材の図のための結果を tok.json に書く。

    .venv/bin/python 2-materials/answers/advanced/aiml/A01-AIML-005/experiment/exp_tok.py

英語の文章は、手元の Python の標準ライブラリの説明文（docstring）を、その場で集めて使う（ファイルには保存しない）。
"""

import csv
import importlib
import inspect
import json
import platform
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
DATA = ROOT / "1-workspace/14-aiml/05-tokenizer/data"
sys.path.insert(0, str(HERE.parent))

import bpe  # noqa: E402
import tokviz  # noqa: E402

SENTENCE = "こもれび珈琲の朝のピークは、1秒に8件の注文が来ます。"
MODULES = ["json", "collections", "itertools", "functools", "pathlib", "re", "datetime", "statistics", "random",
           "string", "textwrap", "typing", "argparse", "logging", "csv", "decimal", "fractions", "heapq", "bisect",
           "shutil", "subprocess", "threading", "queue", "socket", "http.client", "urllib.parse", "email.message",
           "unittest", "doctest", "pdb", "inspect", "dataclasses", "enum", "contextlib", "abc", "io", "os", "tarfile",
           "zipfile", "sqlite3", "asyncio.tasks", "concurrent.futures", "base64", "hashlib", "hmac", "secrets"]


def english_text(limit: int) -> str:
    parts, size = [], 0
    for name in MODULES:
        mod = importlib.import_module(name)
        for obj in [mod] + [v for _, v in inspect.getmembers(mod) if inspect.isclass(v) or inspect.isfunction(v)]:
            doc = inspect.getdoc(obj)
            if doc and doc.isascii():
                parts.append(doc)
                size += len(doc) + 1
                if size >= limit:
                    return "\n".join(parts)[:limit]
    return "\n".join(parts)[:limit]


def truncated(full: bpe.BPE, n_merges: int) -> bpe.BPE:
    """学習した順の最初の n_merges 個だけを使うトークナイザ（同じ文章で、少なく学習したときと同じになる）。"""
    t = bpe.BPE()
    for pair, new_id in full.merges.items():
        if new_id < 256 + n_merges:
            t.merges[pair] = new_id
            t.vocab[new_id] = full.vocab[new_id]
    return t


def main() -> None:
    train = (DATA / "train.txt").read_text(encoding="utf-8")
    test = (DATA / "test.txt").read_text(encoding="utf-8")
    t0 = time.perf_counter()
    full = bpe.BPE()
    full.train(train, 256 + 4000)
    train_s = time.perf_counter() - t0
    sweep = []
    for m in [0, 50, 100, 200, 500, 1000, 2000, 4000]:
        t = truncated(full, m)
        sweep.append({"merges": m, "train": tokviz.stats(t, train), "test": tokviz.stats(t, test)})
        print(m, round(sweep[-1]["train"]["chars_per_token"], 3), round(sweep[-1]["test"]["chars_per_token"], 3))
    pieces = {m: tokviz.pieces(truncated(full, m), SENTENCE) for m in [0, 200, 1000, 4000]}
    first = [(full.vocab[i].decode("utf-8", errors="replace"), full.vocab[i].hex(" ")) for i in range(256, 256 + 30)]
    longest = sorted((full.vocab[i] for i in range(256, 256 + 4000)), key=len, reverse=True)[:30]

    en = english_text(len(train.encode("utf-8")))
    tok_ja, tok_en, tok_mix = bpe.BPE(), bpe.BPE(), bpe.BPE()
    tok_ja.train(train, 256 + 1000)
    tok_en.train(en, 256 + 1000)
    mix = en[: int(len(en) * 0.9)] + "\n" + train[: len(train) // 10]
    tok_mix.train(mix, 256 + 1000)
    with open(DATA / "pairs.tsv", encoding="utf-8") as f:
        pairs = list(csv.DictReader(f, delimiter="\t"))
    lang = {}
    for name, t in [("ja", tok_ja), ("en", tok_en), ("mix", tok_mix)]:
        lang[name] = {"ja_tokens": sum(len(t.encode(p["ja"])) for p in pairs),
                      "en_tokens": sum(len(t.encode(p["en"])) for p in pairs)}
    lang["ja_chars"] = sum(len(p["ja"]) for p in pairs)
    lang["en_chars"] = sum(len(p["en"]) for p in pairs)
    lang["ja_bytes"] = sum(len(p["ja"].encode()) for p in pairs)
    lang["en_bytes"] = sum(len(p["en"].encode()) for p in pairs)
    lang["example"] = {name: {"ja": tokviz.pieces(t, pairs[0]["ja"]), "en": tokviz.pieces(t, pairs[0]["en"])}
                       for name, t in [("ja", tok_ja), ("en", tok_en)]}
    print(json.dumps({k: v for k, v in lang.items() if k != "example"}, ensure_ascii=False))
    out = {"python": platform.python_version(), "machine": platform.machine(), "train_s_4000": train_s,
           "sweep": sweep, "pieces": pieces, "first_merges": first,
           "longest": [b.decode("utf-8", errors="replace") for b in longest], "lang": lang, "en_bytes": len(en.encode())}
    (HERE / "tok.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("train 4000 merges:", round(train_s, 1), "s")
    for m, p in pieces.items():
        print(m, p)
    print(first[:12])
    print(out["longest"][:15])
    print(lang["example"])


if __name__ == "__main__":
    main()
