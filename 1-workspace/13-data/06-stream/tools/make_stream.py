"""13-06 の、注文のストリームを作る（作り物）。

    python 13-data/06-stream/tools/make_stream.py    # fixtures/orders_stream.jsonl を作り直す

12:00〜13:00 の昼の 1 時間に、60 店のタブレットから届いた注文。1 行が 1 通の知らせで、届いた順に並んでいる。
  event_id      注文の番号（同じ注文が 2 回届くことがある）
  store         店の番号
  amount        金額（円）
  event_time    注文した時刻（12:00 からの秒）
  arrival_time  集計の仕組みに届いた時刻（12:00 からの秒）

作った人だけが知っている中身：
  ふつうは 1〜8 秒で届く。たまに 30〜120 秒遅れる
  店 17 は 12:20〜12:35 に回線が切れ、つながった 12:35:30 ごろに、たまった注文をまとめて送った
  知らせの 2% は、届いた確認が失われたため、もう一度届く（同じ event_id）
"""

import json
import random
from pathlib import Path

L = Path(__file__).resolve().parent.parent


def main(seed=6):
    rng = random.Random(seed)
    events, n = [], 0
    for store in range(1, 61):
        t = rng.uniform(0, 40)
        while t < 3600:
            n += 1
            rush = 1.8 if 900 <= t < 2700 else 1.0
            amount = round(rng.lognormvariate(6.9, 0.4) / 10) * 10
            d = rng.uniform(1, 8)
            if rng.random() < 0.03:
                d = rng.uniform(30, 120)
            arrival = t + d
            if store == 17 and 1200 <= t < 2100:
                arrival = 2130 + rng.uniform(0, 4)
            e = {"event_id": f"o{n:05d}", "store": store, "amount": amount,
                 "event_time": round(t, 1), "arrival_time": round(arrival, 1)}
            events.append(e)
            if rng.random() < 0.02:
                events.append(dict(e, arrival_time=round(arrival + rng.uniform(2, 20), 1)))
            t += rng.expovariate(rush / 55)
    events.sort(key=lambda e: (e["arrival_time"], e["event_id"]))
    with open(L / "fixtures" / "orders_stream.jsonl", "w", encoding="utf-8") as f:
        for e in events:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    print(f"{len(events)} 通（注文 {n} 件）を書きました")


if __name__ == "__main__":
    main()
