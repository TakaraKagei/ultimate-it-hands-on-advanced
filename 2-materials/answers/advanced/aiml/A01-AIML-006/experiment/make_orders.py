"""A01-AIML-006 の演習データ（架空の注文）を作る。制作用。

注文は「来店の目的」から作る。同じ目的の注文では、同じ種類の商品は1つだけ選ばれやすい
（コーヒーを2種類頼む人は少ない）。だから、同じ種類の商品は「一緒には買われない」が「周りが似ている」。
"""

import csv
import random
from pathlib import Path

OUT = Path(__file__).resolve().parents[6] / "1-workspace/14-aiml/06-embedding/data"

MENU = {
    "ホットコーヒー": ["ブレンド", "アメリカーノ", "カフェラテ", "カプチーノ", "エスプレッソ"],
    "アイスドリンク": ["アイスコーヒー", "アイスラテ", "コールドブリュー", "アイスティー"],
    "紅茶": ["ダージリン", "アールグレイ", "ミルクティー"],
    "朝食": ["トースト", "ゆで卵", "モーニングサラダ", "ヨーグルト"],
    "昼食": ["サンドイッチ", "パスタ", "スープ", "キッシュ"],
    "スイーツ": ["チーズケーキ", "ガトーショコラ", "プリン", "パンケーキ", "スコーン"],
    "子ども": ["オレンジジュース", "りんごジュース", "キッズプレート"],
    "物販": ["ドリップバッグ", "コーヒー豆", "マグカップ"],
}

# 目的：（重み、[(種類, 選ばれる確率), ...]）
PURPOSES = {
    "朝の通勤": (30, [("ホットコーヒー", 0.95), ("朝食", 0.8), ("朝食", 0.3)]),
    "昼休み": (25, [("昼食", 0.95), ("ホットコーヒー", 0.5), ("紅茶", 0.25), ("スイーツ", 0.15)]),
    "おやつ": (20, [("スイーツ", 0.95), ("紅茶", 0.5), ("ホットコーヒー", 0.4)]),
    "暑い日": (12, [("アイスドリンク", 0.95), ("スイーツ", 0.35)]),
    "家族": (8, [("子ども", 0.95), ("子ども", 0.5), ("スイーツ", 0.5), ("ホットコーヒー", 0.5), ("昼食", 0.4)]),
    "おみやげ": (5, [("物販", 0.95), ("物販", 0.3), ("ホットコーヒー", 0.4)]),
}


def main() -> None:
    rng = random.Random(6)
    names = list(PURPOSES)
    weights = [PURPOSES[n][0] for n in names]
    rows = []
    for _ in range(20000):
        purpose = rng.choices(names, weights)[0]
        items: list[str] = []
        for kind, p in PURPOSES[purpose][1]:
            if rng.random() < p:
                choices = [x for x in MENU[kind] if x not in items]
                # 種類の中でも人気の差をつける（先頭ほど人気）
                w = [1 / (i + 1) ** 0.7 for i in range(len(choices))]
                items.append(rng.choices(choices, w)[0])
        if len(items) >= 2:
            rows.append((len(rows) + 1, " ".join(items)))
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "orders.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["order_id", "items"])
        w.writerows(rows)
    with (OUT / "menu.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["item", "category"])
        for kind, items in MENU.items():
            w.writerows((x, kind) for x in items)
    print(len(rows), "件の注文")


if __name__ == "__main__":
    main()
