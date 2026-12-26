"""後輩の山田さんが書いた、「ときどき遅い」の調べ（A01-NET-001-R1 で調べる対象）。

山田さんの報告：「ping の平均は約20ミリ秒で、ネットワークは速いです。
店のアプリの平均は約100ミリ秒なので、残りの約80ミリ秒はサーバーの処理です。
サーバーを増やしましょう」

    sh tools/capture.sh 3
    python3 review/slow_check.py
"""

import sys


def main(out="out"):
    ping_avg = 20.0      # 店からサーバーへの ping の平均（別の日に測った）
    print(f"ping の平均：{ping_avg:.1f} ミリ秒")

    rows = [line.split(",") for line in open(f"{out}/client.csv", encoding="utf-8").read().splitlines()[1:]]
    total = [float(r[3]) for r in rows]
    app_avg = sum(total) / len(total)
    print(f"アプリの平均：{app_avg:.1f} ミリ秒")
    print(f"→ ネットワークは {ping_avg:.0f} ミリ秒。残りの {app_avg - ping_avg:.0f} ミリ秒は、サーバーの処理")


if __name__ == "__main__":
    main(*sys.argv[1:])
