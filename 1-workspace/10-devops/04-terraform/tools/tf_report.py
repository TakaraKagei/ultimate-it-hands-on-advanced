"""10-04 の分析：自分の drift.py と review.py で、実験の計画を調べる。

    python 10-devops/04-terraform/tools/tf_report.py
"""

import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import drift  # noqa: E402
import review  # noqa: E402

FX = L / "fixtures"
ENVS = ["dev", "stg", "prod"]


def main():
    d = json.loads((FX / "plans.json").read_text())
    rules = json.loads((FX / "rules.json").read_text(encoding="utf-8"))["rules"]
    envs = {e: drift.env_values(d["plans"][f"moved/{e}"], e) for e in ENVS}
    c = drift.compare(envs)
    print(f"[コピーした 3 つの環境を比べる]（{d['terraform']}）")
    print(f"  全部同じ：{len(c['same'])} 個 ／ 違う：{len(c['differ'])} 個 ／ 一部の環境だけ：{len(c['missing'])} 個")
    for k, v in c["differ"].items():
        print(f"    違う {k}：{v}")
    print(f"  全部同じだが、決まりに合わない：{drift.violations(envs, rules)}")
    print("\n[計画]（終了コード・種類ごとの数・判定）")
    for k, p in d["plans"].items():
        env = k.split("/")[1]
        s = {a: n for a, n in review.summary(p).items() if n}
        print(f"  {k:12} {review.exit_meaning(d['exitcodes'][k]):10} {s}  → {review.gate(p, env)}")
        for addr, why in review.risky(p, env)[:3]:
            print(f"      危ない：{addr}（{why}）")
    print("\n[moved を apply したあと、もう一度 plan]")
    for e in ENVS:
        print(f"  {e}：{review.exit_meaning(d['exitcodes'][f'after_apply/{e}'])}")


if __name__ == "__main__":
    main()
