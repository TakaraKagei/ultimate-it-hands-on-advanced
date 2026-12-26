"""10-06 の分析：自分の engine.py と rollout.py で、ワークフローと計画を調べ、影の運用の結果を出す。

    python 10-devops/06-policy/tools/policy_report.py
"""

import json
import sys
from pathlib import Path

import yaml

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
sys.path.insert(0, str(L / "tools"))
import engine  # noqa: E402
import inputs  # noqa: E402
import rollout  # noqa: E402

TODAY = "2026-12-26"


def y(p):
    return yaml.safe_load((L / p).read_text(encoding="utf-8"))


def main():
    rules, yr, ex, cases = y("policies/rules.yaml"), y("review/yamada_rules.yaml"), y("policies/exceptions.yaml"), y("policies/cases.yaml")
    print(f"[調べた結果]（{TODAY}）")
    for it in inputs.load_inputs():
        res, st = engine.decide(engine.evaluate(rules, it), ex, TODAY)
        rs = sorted({f"{s['rule']}:{s['state']}" for s in st})
        print(f"  {it['name']:22} {res:5} 終了コード {engine.exit_code(res)}（fail-on-warn なら {engine.exit_code(res, True)}） {rs}")
    print(f"  見直す届け：{engine.stale(ex, TODAY, rules)}")
    print(f"\n[ポリシーのテスト] 合わない：{rollout.run_tests(rules, cases)} ／ 悪い例のテストがないルール：{rollout.coverage(rules, cases)}")
    print(f"  山田さんのルールで同じテスト：合わない {len(rollout.run_tests(yr, cases))} 件")
    hist = json.loads((L / "fixtures" / "history.json").read_text())
    for name, rs in (("こもれびのルール", rules), ("山田さんのルール", yr)):
        st = rollout.shadow(rs, hist)
        stop, innocent = rollout.blocked_prs(rs, hist)
        print(f"\n[影の運用：{name}] 過去 {len(hist)} 件の PR で、hard で止まる {stop} 件（問題のない PR {innocent} 件）")
        for rid, s in st.items():
            print(f"  {rid:24} 出た {s['hits']:3} 当たり {s['tp']:3} 外れ {s['fp']:3} 見逃し {s['missed']:2} "
                  f"precision {s['precision']} recall {s['recall']} → {rollout.promote(st)[rid]}")


if __name__ == "__main__":
    main()
