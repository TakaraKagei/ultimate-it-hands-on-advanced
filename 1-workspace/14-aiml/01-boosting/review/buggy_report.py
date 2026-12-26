"""後輩の山田さんが書いた、来店数の予測の報告（A01-AIML-001-R1 で調べる対象）。

社長への報告では「この予測は、平均で○人しか外れません」と書いた。
ところが、2025年7月からの半年で実際に使うと、ずっと大きく外れた。

    python review/buggy_report.py
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sales  # noqa: E402
from search import random_configs, search  # noqa: E402
from tree import GBDT  # noqa: E402


def time_splits(n, k, test_size):
    out = []
    for i in range(k):
        end = n - (k - i) * test_size
        out.append((np.arange(0, end + test_size), np.arange(end, end + test_size)))
    return out


def report():
    d = sales.load()
    dev, test = sales.split(d, "2025-07-01")
    space = {"n_trees": (30, 800), "lr": (0.01, 0.5), "max_depth": [1, 2, 3, 4, 5, 6],
             "min_leaf": [2, 5, 10, 20, 50], "subsample": [0.5, 0.7, 1.0]}
    configs = random_configs(space, 40, np.random.default_rng(1))
    best, score, _ = search(configs, dev["X"], dev["y"], time_splits(len(dev["y"]), 3, 180))
    print(f"報告：この予測は、平均で {score:.1f} 人しか外れません（設定：{best}）")
    real = sales.mae(test["y"], GBDT(**best).fit(dev["X"], dev["y"]).predict(test["X"]))
    print(f"実際の半年：平均で {real:.1f} 人外れた")


if __name__ == "__main__":
    report()
