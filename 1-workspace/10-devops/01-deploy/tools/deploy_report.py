"""10-01 の分析：自分の split.py と canary.py で、実験の記録を調べる。

    python 10-devops/01-deploy/tools/deploy_report.py
"""

import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import canary  # noqa: E402
import split  # noqa: E402

LOG = L / "fixtures" / "deploy_log.json"


def main():
    d = json.loads(LOG.read_text())
    sp = [(10, "v2"), (None, "v1")]
    ok = sum(split.pool(u, sp) == v for u, v in d["split10"].items())
    print(f"[振り分け] nginx の結果と、自分の計算が一致：{ok} / {len(d['split10'])} 人")
    names = {"bluegreen": "ブルーグリーン（健康な v2・4 秒で切りかえ・8 秒で戻す）",
             "canary_bad": "カナリア（8% 失敗する v2・5→25→50→100%）",
             "bigbang_bad": "一気に（同じ v2 を 100%）",
             "canary_slow": "カナリア（60 ミリ秒遅い v2・10%）"}
    for run, name in names.items():
        rows = d["runs"][run]["rows"]
        a = canary.auto_canary(rows)
        v1, v2 = canary.stats(rows, "v1"), canary.stats(rows, "v2")
        print(f"\n[{name}]")
        print(f"  v1：{v1['n']} 件・失敗 {v1['errors']}・p95 {v1['p95']} ms ／ v2：{v2['n']} 件・失敗 {v2['errors']}・p95 {v2['p95']} ms")
        if a["stopped_at"] is None:
            print(f"  自動の判定では止まらなかった。v2 の失敗 {a['total_failed']} 件")
        else:
            print(f"  {a['stopped_at']} 秒で止める（{a['reason']}）。それまでの失敗 {a['failed_requests']} 件・{a['failed_users']} 人"
                  f"（止めなければ {a['total_failed']} 件）")


if __name__ == "__main__":
    main()
