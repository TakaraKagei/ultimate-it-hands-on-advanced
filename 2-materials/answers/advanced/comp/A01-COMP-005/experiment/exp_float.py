"""01章05の図のための実験（1分ほど）。

    .venv/bin/python 2-materials/answers/advanced/comp/A01-COMP-005/experiment/exp_float.py
"""

import json
import math
import sys
import time
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import fp  # noqa: E402
import money  # noqa: E402


def main():
    out = {}
    # 1. 0.1 を n 回足す
    rows = []
    for k in range(1, 8):
        n = 10 ** k
        xs = [0.1] * n
        t0 = time.perf_counter(); s1 = 0.0
        for x in xs:
            s1 += x
        t1 = time.perf_counter(); s2 = fp.kahan_sum(xs); t2 = time.perf_counter(); s3 = math.fsum(xs); t3 = time.perf_counter()
        t4 = time.perf_counter(); s4 = sum(xs); t5 = time.perf_counter()
        exact = Fraction(n, 10)
        rows.append({"n": n, "naive": float(abs(Fraction(s1) - exact)), "kahan": float(abs(Fraction(s2) - exact)),
                     "fsum": float(abs(Fraction(s3) - exact)), "builtin": float(abs(Fraction(s4) - exact)), "t_builtin": (t5 - t4) / n * 1e9, "repr": float(abs(Fraction(0.1) * n - exact)),
                     "t_naive": (t1 - t0) / n * 1e9, "t_kahan": (t2 - t1) / n * 1e9, "t_fsum": (t3 - t2) / n * 1e9,
                     "s_naive": repr(s1)})
        print(rows[-1], flush=True)
    out["sum"] = rows
    # 2. 数の大きさと間隔
    out["ulp"] = [{"x": 2.0 ** k, "ulp": fp.ulp(2.0 ** k)} for k in range(-4, 60, 2)]
    out["edge"] = {"2^53": 2 ** 53, "2^53+1 as float": float(2 ** 53 + 1) == 2 ** 53}
    # 3. 桁落ち：分散
    rng = np.random.default_rng(1)
    base = rng.normal(0, 30, 10000)       # ばらつき（標準偏差30）
    var_true = float(np.var(base))
    rows = []
    for off in [0, 1e3, 1e5, 1e6, 1e7, 1e8, 1e9, 1.78e9, 1e10]:
        xs = (base + off).tolist()
        rows.append({"offset": off, "naive": fp.naive_var(xs), "two_pass": fp.two_pass_var(xs), "true": var_true})
        print(rows[-1], flush=True)
    out["var"] = rows
    # 4. 丸め
    vals = ["0.5", "1.5", "2.5", "3.5", "2.675"]
    out["round"] = [{"x": v, "round": round(float(v)) if v != "2.675" else round(2.675, 2),
                     "half_up": str(Decimal(v).quantize(Decimal("1") if v != "2.675" else Decimal("0.01"), rounding="ROUND_HALF_UP")),
                     "exact_float": str(Decimal(float(v)))} for v in vals]
    # 5. 1円未満の税で、round と四捨五入が分かれる割合
    diff = sum(1 for p in range(1, 10001) if round(p * 1.1) != money.tax_included(p))
    out["tax_diff"] = diff / 10000
    # 6. ビット
    out["bits"] = {str(v): fp.bits(v) for v in (0.1, 0.5, 1.0, 1.5, -2.0, 1782864034.0)}
    (HERE / "float.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
