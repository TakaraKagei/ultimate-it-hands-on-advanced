"""10-05 の分析：自分の sbom.py と provenance.py で、部品・ライセンス・来歴・置き場を調べる。

    python 10-devops/05-supply/tools/supply_report.py
"""

import base64
import json
import sys
from collections import Counter
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import provenance  # noqa: E402
import sbom  # noqa: E402

FX = L / "fixtures"


def main():
    pk = json.loads((FX / "packages.json").read_text())
    pol = json.loads((FX / "license_policy.json").read_text(encoding="utf-8"))
    bom = sbom.sbom(pk, pol)
    v = {p["name"]: sbom.verdict(sbom.license_of(p, pol), pol) for p in pk}
    print(f"[部品の一覧] {len(bom['components'])} 個・依存の記録 {len(bom['dependencies'])} 個 ・ライセンス {dict(Counter(v.values()))}")
    for n, x in v.items():
        if x != "allow":
            p = next(q for q in pk if q["name"] == n)
            print(f"  人が確かめる：{n}（{sbom.license_of(p, pol)}）← 使っている部品：{sbom.who_pulls(bom, n) or 'なし（直接）'}")
    d = json.loads((FX / "builds.json").read_text())
    print(f"\n[来歴] 同じ中身から同じ成果物ができる：{d['reproducible']}")
    for c, b in d["cases"].items():
        r = provenance.check(base64.b64decode(b["artifact"]), b["envelope"], d["trusted_keys"], d["expected"])
        print(f"  {c:18} {'OK' if not r else '断る：' + ', '.join(r)}")
    ix = json.loads((FX / "indexes.json").read_text(encoding="utf-8"))
    print("\n[置き場の選び方]")
    for n in ("komorebi-utils", "tinyhttp"):
        print(f"  {n}：いちばん新しい版を選ぶ → {provenance.resolve(ix, n)} ／ 置き場を決める → "
              f"{provenance.resolve(ix, n, 'pinned', {'komorebi-utils': 'internal'})}")
    names = set(ix["public"]) | set(ix["internal"])
    print(f"  有名な名前に似ている：{provenance.lookalikes(names, ix['popular'])}")


if __name__ == "__main__":
    main()
