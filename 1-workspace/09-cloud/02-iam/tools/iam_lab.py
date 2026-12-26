"""09-02 の実験：自分の判定器（iam_eval.py）を、AWS の公式のシミュレーターの結果と比べ、権限の広さを数える。

    python 09-cloud/02-iam/tools/iam_lab.py

AWS への接続はしない。シミュレーターの結果は fixtures/aws_sim.json（out/aws_sim.json があれば、そちら）を使う。
"""

import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import iam_eval  # noqa: E402

FX = L / "fixtures"


def main():
    cases = json.loads((FX / "cases.json").read_text(encoding="utf-8"))["cases"]
    simf = L / "out" / "aws_sim.json"
    if simf.exists():
        sim = {k: v["decision"] for k, v in json.loads(simf.read_text()).items()}
        src = "out/aws_sim.json（自分で実行した結果）"
    else:
        sim = json.loads((FX / "aws_sim.json").read_text())["decisions"]
        src = "fixtures/aws_sim.json（記録）"
    rows, same = [], 0
    for c in cases:
        r = iam_eval.evaluate(c["request"], c["policies"])
        ok = r["decision"] == sim[c["id"]]
        same += ok
        rows.append({"id": c["id"], "note": c["note"], "mine": r["decision"], "by": r["by"], "aws": sim[c["id"]], "same": ok})
        if not ok:
            print(f"✗ {c['id']} {c['note']}：自分 {r['decision']}（{r['by']}）／AWS {sim[c['id']]}")
    print(f"AWS のシミュレーター（{src}）と一致：{same} / {len(cases)}")

    actions = [tuple(line.split()) for line in (FX / "actions.txt").read_text().splitlines()
               if line and not line.startswith("#")]
    yp = json.loads((FX / "yamada_policies.json").read_text(encoding="utf-8"))
    req = {"principal": "arn:aws:iam::111122223333:role/order-app", "principal_account": "111122223333",
           "action": "", "resource": "*", "resource_account": "111122223333",
           "context": {"aws:RequestedRegion": "ap-northeast-1", "aws:SecureTransport": "true"}}
    radius = {}
    for name in ["app_role", "app_role_fixed"]:
        allowed = iam_eval.allowed_actions(req, {"identity": [yp[name]]}, actions)
        radius[name] = allowed
        print(f"{name}：見本の {len(actions)} 操作のうち {len(allowed)} 操作を許す")
    ext = iam_eval.external_access(yp["bucket"], "111122223333")
    for sid, who, has_cond in ext:
        print(f"外への許可：{sid} → {who}（条件{'あり' if has_cond else 'なし'}）")
    (L / "out").mkdir(exist_ok=True)
    (L / "out" / "iam.json").write_text(json.dumps({"match": same, "total": len(cases), "rows": rows, "radius": radius,
                                                    "actions": len(actions), "external": ext}, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
