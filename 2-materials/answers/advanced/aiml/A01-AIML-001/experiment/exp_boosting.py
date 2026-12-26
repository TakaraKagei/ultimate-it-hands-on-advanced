"""14章01の図のための実験（数分）。

    .venv/bin/python 2-materials/answers/advanced/aiml/A01-AIML-001/experiment/exp_boosting.py
"""

import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
sys.path[:0] = [str(HERE.parent), str(ROOT / "1-workspace/14-aiml/01-boosting")]
import sales  # noqa: E402
import search as S  # noqa: E402
from tree import GBDT  # noqa: E402

SPACE = {"n_trees": (30, 800), "lr": (0.01, 0.5), "max_depth": [1, 2, 3, 4, 5, 6],
         "min_leaf": [2, 5, 10, 20, 50], "subsample": [0.5, 0.7, 1.0]}
DEFAULT = {"n_trees": 300, "lr": 0.1, "max_depth": 3}


def lin_feats(X):
    wd = np.eye(7)[X[:, 0].astype(int)]
    mo = np.eye(12)[X[:, 1].astype(int) - 1]
    return np.column_stack([wd, mo, X[:, 2:], np.ones(len(X))])


def main():
    d = sales.load()
    dev, test = sales.split(d, "2025-07-01")
    X, y, Xt, yt = dev["X"], dev["y"], test["X"], test["y"]
    n = len(y)
    out = {"n_dev": n, "n_test": len(yt)}
    real = lambda p: sales.mae(yt, GBDT(**p).fit(X, y).predict(Xt))  # noqa: E731

    # 1. 比べる相手
    w, *_ = np.linalg.lstsq(lin_feats(X), y, rcond=None)
    gb = GBDT(**DEFAULT).fit(X, y)
    pg = gb.predict(Xt)
    out["models"] = {
        "平均": sales.mae(yt, y.mean()),
        "前の日と同じ": sales.mae(yt, Xt[:, 6]),
        "線形回帰": sales.mae(yt, lin_feats(Xt) @ w),
        "木1本（深さ3）": sales.mae(yt, GBDT(1, 1.0, 3).fit(X, y).predict(Xt)),
        "木1本（深さ12）": sales.mae(yt, GBDT(1, 1.0, 12, 1).fit(X, y).predict(Xt)),
        "勾配ブースティング": sales.mae(yt, pg),
    }
    out["bias"] = float(np.mean(pg - yt))
    out["series"] = {"date": test["date"].tolist(), "y": yt.tolist(), "pred": pg.tolist()}
    # 傾向を先に直線で取ってから、残りを木で当てる
    t_dev, t_test = np.arange(n), np.arange(n, n + len(yt))
    a, b = np.polyfit(t_dev, y, 1)
    resid = GBDT(**DEFAULT).fit(X, y - (a * t_dev + b))
    pd_ = resid.predict(Xt) + a * t_test + b
    out["detrend"] = {"mae": sales.mae(yt, pd_), "bias": float(np.mean(pd_ - yt)), "slope": float(a)}
    print("models", {k: round(v, 1) for k, v in out["models"].items()}, "bias", round(out["bias"], 1), out["detrend"], flush=True)

    # 2. 木の数と学習率
    out["curves"] = {}
    for lr in (0.3, 0.1, 0.03):
        m = GBDT(800, lr, 3).fit(X, y)
        out["curves"][str(lr)] = {"test": np.abs(m.staged(Xt) - yt).mean(1).tolist(),
                                  "train": np.abs(m.staged(X) - y).mean(1).tolist()}
    # 3. 深さと組み合わせ（週末の増え方を、晴れと雨で）
    base = Xt.copy()
    out["interaction"] = {"本当の関係": {"晴れ": 90.0, "雨": 31.5}}
    for depth in (1, 3):
        m = GBDT(400, 0.1, depth).fit(X, y)
        res = {}
        for name, rain in (("晴れ", 0.0), ("雨", 20.0)):
            we, wd = base.copy(), base.copy()
            we[:, 0], wd[:, 0] = 5, 2
            we[:, 2] = wd[:, 2] = 0
            we[:, 5] = wd[:, 5] = rain
            res[name] = float(np.mean(m.predict(we) - m.predict(wd)))
        out["interaction"][f"深さ{depth}"] = res
    print("interaction", out["interaction"], flush=True)

    # 4. 検証の分け方
    kf = S.kfold(n, 5, np.random.default_rng(0))
    ts = S.time_splits(n, 3, 180)   # 本番と同じく、半年先までを当てる
    out["cv"] = {"シャッフル": S.cv_mae(DEFAULT, X, y, kf), "時間の順": S.cv_mae(DEFAULT, X, y, ts), "本当の未来": out["models"]["勾配ブースティング"]}
    print("cv", out["cv"], flush=True)

    # 5. 探す：40の設定を、それぞれの分け方で
    cf = S.random_configs(SPACE, 40, np.random.default_rng(1))
    t0 = time.perf_counter()
    sc_ts = S.search(cf, X, y, ts)[2]
    sc_kf = S.search(cf, X, y, kf)[2]
    reals = [real(c) for c in cf]
    out["configs"] = [{**c, "time_cv": a_, "shuffle_cv": b_, "real": r} for c, a_, b_, r in zip(cf, sc_ts, sc_kf, reals)]
    print("search", round(time.perf_counter() - t0, 1), "s", flush=True)
    # 試した数を増やすと
    rng = np.random.default_rng(5)
    opt = []
    for k in (1, 2, 5, 10, 20, 40):
        bests, picks = [], []
        for _ in range(300):
            idx = rng.choice(40, k, replace=False)
            j = idx[np.argmin(np.array(sc_ts)[idx])]
            bests.append(sc_ts[j]); picks.append(reals[j])
        opt.append({"k": k, "best_cv": float(np.mean(bests)), "real": float(np.mean(picks))})
    out["optimism"] = opt
    print("optimism", [(o["k"], round(o["best_cv"], 1), round(o["real"], 1)) for o in opt], flush=True)

    # 6. 入れ子の交差検証
    t0 = time.perf_counter()
    inner = lambda m: S.time_splits(m, 3, 60)  # noqa: E731
    maes, chosen = S.nested_cv(cf, X, y, ts, inner)
    j = int(np.argmin(sc_ts))
    out["nested"] = {"outer": maes, "nested_mean": float(np.mean(maes)), "flat_best": sc_ts[j],
                     "flat_best_real": reals[j], "chosen": chosen}
    print("nested", round(time.perf_counter() - t0, 1), "s", round(np.mean(maes), 1), "flat", round(sc_ts[j], 1), "real", round(reals[j], 1), flush=True)

    # 7. 格子と、ランダム（16回ずつ）
    gspace = {"lr": [0.03, 0.3], "max_depth": [2, 5], "min_leaf": [5, 30], "n_trees": [100, 400]}
    rspace = {"lr": (0.01, 0.5), "max_depth": (1, 6), "min_leaf": (2, 50), "n_trees": (30, 800)}
    g = S.grid(gspace)
    gb_, gs, gsc = S.search(g, X, y, ts)
    out["grid"] = {"best": gb_, "cv": gs, "real": real(gb_), "configs": [{**c, "cv": s} for c, s in zip(g, gsc)]}
    rand = []
    for seed in range(20):
        rc = S.random_configs(rspace, 16, np.random.default_rng(100 + seed))
        rb, rs, rsc = S.search(rc, X, y, ts)
        rand.append({"best": rb, "cv": rs, "real": real(rb), "configs": [{**c, "cv": s} for c, s in zip(rc, rsc)] if seed == 0 else None})
    out["random"] = rand
    print("grid", round(gs, 1), round(out["grid"]["real"], 1), "random cv", np.round(sorted(r["cv"] for r in rand), 1),
          "real median", round(float(np.median([r["real"] for r in rand])), 1), flush=True)

    # 8. かかる時間
    t0 = time.perf_counter()
    GBDT(**DEFAULT).fit(X, y)
    out["fit_seconds"] = time.perf_counter() - t0
    (HERE / "boosting.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
