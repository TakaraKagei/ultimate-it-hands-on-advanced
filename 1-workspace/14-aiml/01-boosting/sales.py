"""来店数のデータを読む道具（14章01。最初からあるファイル）。

    import sales
    d = sales.load()                      # data/visits.csv
    dev, test = sales.split(d, "2025-07-01")
    b = sales.Binner(32).fit(dev["X"])
    Xb = b.transform(dev["X"])            # 各列を 0〜31 の「区切りの番号」にする
    print(sales.mae(dev["y"], dev["y"].mean()))
"""

from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
FEATURES = ["weekday", "month", "holiday", "event", "temp", "rain", "lag1", "lag7"]
NAMES = {"weekday": "曜日", "month": "月", "holiday": "祝日", "event": "近くの催し", "temp": "気温",
         "rain": "雨の量", "lag1": "前の日の来店数", "lag7": "7日前の来店数"}


def load(path=HERE / "data/visits.csv"):
    lines = Path(path).read_text(encoding="utf-8").strip().split("\n")
    head = lines[0].split(",")
    rows = [line.split(",") for line in lines[1:]]
    cols = {h: [r[i] for r in rows] for i, h in enumerate(head)}
    X = np.array([[float(v) for v in cols[f]] for f in FEATURES]).T
    return {"date": np.array(cols["date"]), "X": X, "y": np.array([float(v) for v in cols["visits"]]),
            "features": FEATURES}


def split(d, date):
    """date より前と、date 以降に分ける（未来のデータを、学習に混ぜない）。"""
    m = d["date"] < date
    part = lambda k: {"date": d["date"][k], "X": d["X"][k], "y": d["y"][k], "features": d["features"]}  # noqa: E731
    return part(m), part(~m)


class Binner:
    """各列の値を、だいたい同じ数ずつに区切って、0, 1, 2, … の番号にする（ヒストグラム）。"""

    def __init__(self, n_bins=32):
        self.n_bins = n_bins

    def fit(self, X):
        q = np.linspace(0, 1, self.n_bins + 1)[1:-1]
        self.edges = [np.unique(np.quantile(X[:, j], q)) for j in range(X.shape[1])]
        return self

    def transform(self, X):
        return np.stack([np.searchsorted(e, X[:, j], side="right") for j, e in enumerate(self.edges)], axis=1)


def mae(y, pred):
    """平均絶対誤差：外れた人数の平均。"""
    return float(np.mean(np.abs(np.asarray(y) - pred)))
