"""自分の logcost.py・logpolicy.py で、4 つの方針を比べる。

    python 12-ops/07-logcost/tools/compare.py [台数（初期値 200）]
"""

import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import logcost as C     # noqa: E402
import logpolicy as P   # noqa: E402

n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
rows = C.load(L / "fixtures" / "app_1h.jsonl.gz")
print(f"{len(rows)} 行、{sum(r['_bytes'] for r in rows):,} バイト（1 台・1 時間）。{n} 台・90 日残すとして")
print(f"{'方針':14s}{'残る量':>8s}{'失敗の全体':>10s}{'遅い要求':>8s}{'個人情報':>8s}{'失敗の割合':>10s}{'1か月':>10s}")
plans = [("全部", rows), ("WARN以上", P.drop_below(rows)), ("INFO以上", P.drop_below(rows, "INFO")),
         ("行で10%", P.random_lines(rows, 0.1)), ("リクエストで", P.smart(rows))]
for name, kept in plans:
    ev = P.evaluate(rows, kept)
    cost = C.monthly_cost(C.gib_per_day(sum(r["_bytes"] for r in kept), n), retention_days=90)
    er = P.error_rate(kept, "/orders")
    print(f"{name:14s}{ev['bytes_pct']:>7.1f}%{ev['errors_complete']:>10.0%}{ev['slow_kept']:>8.0%}{ev['pii_lines']:>8d}"
          f"{'―' if er is None else f'{er:.2f}%':>10s}{'$' + format(cost['total'], ',.0f'):>10s}")
