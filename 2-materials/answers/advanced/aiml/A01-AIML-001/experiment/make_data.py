"""14章01の練習用データ（架空）を作る。こもれび珈琲・駅前店の、3年分の1日ごとの来店数。

    .venv/bin/python 2-materials/answers/advanced/aiml/A01-AIML-001/experiment/make_data.py
"""

import datetime as dt
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[6]
OUT = ROOT / "1-workspace/14-aiml/01-boosting/data/visits.csv"

# 祝日（架空のお店の暦。毎年同じ日付にしている）
HOLIDAYS = {(1, 1), (1, 2), (1, 3), (1, 13), (2, 11), (2, 23), (3, 20), (4, 29), (5, 3), (5, 4), (5, 5),
            (7, 15), (8, 11), (9, 16), (9, 23), (10, 14), (11, 3), (11, 23), (12, 30), (12, 31)}


def main():
    rng = np.random.default_rng(2024)
    start = dt.date(2023, 1, 1)
    n = 365 * 3 + 1
    rows = []
    ar = 0.0
    for i in range(n):
        d = start + dt.timedelta(days=i)
        doy = d.timetuple().tm_yday
        temp = 16 - 10 * np.cos(2 * np.pi * (doy - 20) / 365) + rng.normal(0, 3)
        rainy_season = 1.8 if d.month in (6, 7, 9) else 1.0
        rain = rng.exponential(12 * rainy_season) if rng.random() < 0.28 * rainy_season else 0.0
        holiday = int((d.month, d.day) in HOLIDAYS)
        event = int(rng.random() < 0.05)
        weekend = int(d.weekday() >= 5 or holiday)
        # 本当の関係（学習者には見せない）
        y = 260 + 0.06 * i
        y += 90 * weekend * (0.35 if rain > 5 else 1.0)     # 週末の増え方は、雨で減る（組み合わせ）
        y += -25 * (rain > 5) - 0.8 * min(rain, 40)
        y += 6 * max(0, temp - 22) - 9 * max(0, temp - 31)   # 暑いと冷たい飲み物で増えるが、暑すぎると減る
        y += -4 * max(0, 6 - temp)
        y += (140 if rain <= 5 else 30) * event              # 近くの催し。雨だと人が来ない
        y += 40 * (d.month == 12 and d.day >= 20)
        ar = 0.7 * ar + rng.normal(0, 14)                     # 日ごとに続くゆらぎ
        y += ar + rng.normal(0, 10)
        rows.append([d.isoformat(), d.weekday(), d.month, holiday, event, round(temp, 1), round(rain, 1), int(round(max(y, 30)))])
    vis = [r[-1] for r in rows]
    lines = ["date,weekday,month,holiday,event,temp,rain,lag1,lag7,visits"]
    for i, r in enumerate(rows):
        if i < 7:
            continue
        lines.append(",".join(map(str, r[:-1] + [vis[i - 1], vis[i - 7], r[-1]])))
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    v = np.array(vis[7:])
    print(len(lines) - 1, "rows", v.mean().round(1), v.std().round(1), v.min(), v.max())


if __name__ == "__main__":
    main()
