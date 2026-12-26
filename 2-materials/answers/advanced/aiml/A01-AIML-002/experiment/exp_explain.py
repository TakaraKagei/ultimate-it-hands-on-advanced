"""14章02の図のための実験（30秒ほど）。

    .venv/bin/python 2-materials/answers/advanced/aiml/A01-AIML-002/experiment/exp_explain.py
"""

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
sys.path[:0] = [str(HERE.parent), str(ROOT / "2-materials/answers/advanced/aiml/A01-AIML-001"),
                str(ROOT / "1-workspace/14-aiml/01-boosting")]
import explain as E  # noqa: E402
import sales  # noqa: E402
import shapley as SH  # noqa: E402
from tree import GBDT  # noqa: E402


def split_share(model, d):
    cnt = np.zeros(d)
    for tr in model.trees:
        for nd in tr:
            if nd[0] >= 0:
                cnt[nd[0]] += 1
    return (cnt / cnt.sum()).tolist()


def main():
    d = sales.load()
    dev, test = sales.split(d, "2025-07-01")
    X, y, Xt, yt = dev["X"], dev["y"], test["X"], test["y"]
    out = {"features": [sales.NAMES[f] for f in sales.FEATURES]}
    m = GBDT(300, 0.1, 3).fit(X, y)
    rng = np.random.default_rng(0)

    # 1. シャッフルしたときの重要度：未来の半年と、学習に使ったデータ
    mu, sd = E.permutation_importance(m.predict, Xt, yt, rng, repeats=10)
    mu_tr, sd_tr = E.permutation_importance(m.predict, X, y, rng, repeats=10)
    out["perm"] = {"test": mu.tolist(), "test_sd": sd.tolist(), "train": mu_tr.tolist(), "train_sd": sd_tr.tolist()}

    # 2. 意味のない列（レシートの番号の下2桁）を足す
    noise = lambda n: np.random.default_rng(n).integers(0, 100, n)  # noqa: E731
    Xn, Xtn = np.column_stack([X, noise(len(X))]), np.column_stack([Xt, noise(len(Xt))])
    mn = GBDT(300, 0.1, 3).fit(Xn, y)
    out["noise"] = {"split": split_share(mn, 9),
                    "perm_train": E.permutation_importance(mn.predict, Xn, y, rng, repeats=10)[0].tolist(),
                    "perm_test": E.permutation_importance(mn.predict, Xtn, yt, rng, repeats=10)[0].tolist()}

    # 3. ほとんど同じ列（気温を2つの温度計で測る）
    copy = lambda A, s: np.column_stack([A, A[:, 4] + np.random.default_rng(s).normal(0, 0.5, len(A))])  # noqa: E731
    Xc, Xtc = copy(X, 1), copy(Xt, 2)
    mc = GBDT(300, 0.1, 3).fit(Xc, y)
    out["copy"] = E.permutation_importance(mc.predict, Xtc, yt, rng, repeats=10)[0].tolist()
    print("perm", np.round(mu, 1), "copy", np.round(out["copy"], 1))

    # 4. 部分依存と ICE
    temps = np.linspace(-2, 36, 39)
    rains = np.linspace(0, 40, 41)
    out["pd_temp"] = {"x": temps.tolist(), "y": E.partial_dependence(m.predict, Xt, 4, temps).tolist()}
    sub = Xt[np.random.default_rng(3).choice(len(Xt), 60, replace=False)]
    out["ice_rain"] = {"x": rains.tolist(), "rows": E.ice(m.predict, sub, 5, rains).tolist(),
                       "weekend": ((sub[:, 0] >= 5) | (sub[:, 2] == 1)).tolist()}
    out["pd_rain"] = E.partial_dependence(m.predict, Xt, 5, rains).tolist()
    # 本当の関係（データを作った式の、気温の部分）
    out["true_temp"] = [6 * max(0, t - 22) - 9 * max(0, t - 31) - 4 * max(0, 6 - t) for t in temps]
    # 夏の行だけ・冬の行だけで見た気温の部分依存（ありえない組み合わせ）
    summer, winter = Xt[np.isin(Xt[:, 1], [7, 8])], Xt[np.isin(Xt[:, 1], [12])]
    out["pd_temp_season"] = {"summer_n": len(summer), "winter_n": len(winter),
                             "summer": E.partial_dependence(m.predict, summer, 4, temps).tolist(),
                             "winter": E.partial_dependence(m.predict, winter, 4, temps).tolist(),
                             "summer_range": [float(summer[:, 4].min()), float(summer[:, 4].max())],
                             "winter_range": [float(winter[:, 4].min()), float(winter[:, 4].max())]}

    # 5. シャープレイ値
    bg = X[np.random.default_rng(1).choice(len(X), 100, replace=False)]
    days = {}
    for name, cond in (("雨の土曜", (Xt[:, 0] == 5) & (Xt[:, 5] > 5)), ("催しのある晴れの日", (Xt[:, 3] == 1) & (Xt[:, 5] == 0))):
        i = int(np.where(cond)[0][0])
        phi, base = SH.shapley(m.predict, Xt[i], bg)
        days[name] = {"date": str(test["date"][i]), "x": Xt[i].tolist(), "y": float(yt[i]), "phi": phi.tolist(),
                      "base": float(base), "pred": float(m.predict(Xt[i:i + 1])[0])}
        print(name, days[name]["date"], round(base, 1), np.round(phi, 1), round(days[name]["pred"], 1), yt[i])
    out["days"] = days
    allphi = np.array([SH.shapley(m.predict, x, bg)[0] for x in Xt])
    out["mean_abs_shap"] = np.abs(allphi).mean(0).tolist()
    out["shap_rain"] = {"x": Xt[:, 5].tolist(), "phi": allphi[:, 5].tolist(), "weekend": ((Xt[:, 0] >= 5) | (Xt[:, 2] == 1)).tolist()}
    print("mean|shap|", np.round(out["mean_abs_shap"], 1))
    (HERE / "explain.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
