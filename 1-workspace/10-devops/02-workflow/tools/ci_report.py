"""10-02 の分析：自分の plan.py と shard.py で、2 つの CI の時間と値段を比べる。

    python 10-devops/02-workflow/tools/ci_report.py
"""

import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import plan  # noqa: E402
import shard  # noqa: E402

FX = L / "fixtures"
WF = L / "project" / ".github" / "workflows"


def main():
    m = json.loads((FX / "ci_measured.json").read_text())
    u = json.loads((FX / "usage.json").read_text(encoding="utf-8"))
    st, price = u["step_seconds"], u["prices_usd_per_min"]
    tm = {f: v["seconds"] for f, v in m["serial"]["files"].items()}
    print("[テストを 4 つに分ける]（測った時間から計算）")
    print(f"  合計 {sum(tm.values()):.2f} 秒 → 名前の順 {shard.makespan(shard.naive(sorted(tm), 4), tm)} 秒 ／ 長い順 {shard.makespan(shard.lpt(tm, 4), tm)} 秒")
    lpt = shard.lpt(tm, 4)

    y, g = plan.load(WF / "ci_yamada.yml"), plan.load(WF / "ci.yml")

    def sec_y(job, c):
        return st["checkout"] + m["build_miss"]["wall"] + st["lint"] + m["serial"]["wall"] + st["build_image"]

    def sec_g(job, c):
        if job == "test":
            return st["checkout"] + m["build_hit"]["wall"] + sum(tm[f] for f in lpt[c["shard"]])
        return {"changes": st["changes"], "lint": st["checkout"] + st["lint"], "build": st["checkout"] + st["build_image"], "ok": st["ok"]}[job]

    for name, wf, sec, os_of in [("山田さん", y, sec_y, lambda j, c: c["os"]), ("直した後", g, sec_g, lambda j, c: "ubuntu-latest")]:
        inst = plan.instances(wf)
        sch = plan.schedule(wf, sec)
        usd = plan.billed_usd([(os_of(j, c), sec(j, c)) for j, cs in inst.items() for c in cs], price)
        print(f"\n[{name}] ジョブ {sum(len(v) for v in inst.values())} 個・待つ時間 {sch['wall']} 秒（{' → '.join(sch['path'])}）・1 回 {usd} ドル")
        if wf is y:
            runs = u["pushes_per_month"] * (1 + u["pr_pushes_share"])
            print(f"  1か月：push {u['pushes_per_month']} 回 + PR のブランチでは pull_request でも動く → {runs:.0f} 回 × {usd} = {runs * usd:,.0f} ドル")
        else:
            n = u["pushes_per_month"]
            full = n * (1 - u["docs_only_share"]) * (1 - u["superseded_share"] * u["pr_pushes_share"])
            light = n * u["docs_only_share"]
            small = plan.billed_usd([("ubuntu-latest", st["changes"]), ("ubuntu-latest", st["ok"])], price)
            print(f"  1か月：全部動く {full:.0f} 回 + ドキュメントだけ {light:.0f} 回（changes と ok だけ）= {full * usd + light * small:,.1f} ドル")
    print("\n[必須のチェック]")
    print(f"  山田さん：ドキュメントだけの変更で Pending のまま → {shard.pending(u['required_checks_yamada'], ['docs-lint'])}")
    print(f"  直した後：いつも ok が動く → {shard.pending(u['required_checks_fixed'], ['ci / ok'])}")


if __name__ == "__main__":
    main()
