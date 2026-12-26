"""10-03 の分析：自分の jwt_verify.py と trust.py で、実験のトークンを確かめる。

    python 10-devops/03-oidc/tools/oidc_report.py
"""

import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
sys.path.insert(0, str(L / "tools"))
import jwt_verify  # noqa: E402
import trust  # noqa: E402

FX = L / "fixtures"
ISS = "https://token.actions.githubusercontent.com"


def main():
    d = json.loads((FX / "tokens.json").read_text())
    roles = json.loads((FX / "roles.json").read_text(encoding="utf-8"))
    names = ["yamada_deploy", "deploy_prod", "read_only"]
    print(f"{'トークン':14} {'openssl':11} {'自分の判定':16} " + " ".join(f"{n:13}" for n in names))
    for c, v in d["cases"].items():
        ok, why = jwt_verify.verify(v["token"], d["jwks"], d["now"], ISS, "sts.amazonaws.com")
        roles_ok = ""
        if ok:
            _, p, _, _ = jwt_verify.decode(v["token"])
            roles_ok = " ".join(f"{'使える' if trust.can_assume(roles[n], p) else '-':13}" for n in names)
        print(f"{c:16} {v['sts']['signature']:11} {('OK' if ok else '断る：' + why):16} {roles_ok}")
    print("\n[信頼ポリシーの危ないところ]")
    for n in names:
        print(f"  {n}：{trust.warnings(roles[n]) or 'なし'}")
    import naive_verify  # tools/ にある危ない見本
    print("\n[山田さんの確かめ方（alg を信じる）で通ってしまうトークン]")
    for c in ("alg_none", "hs256_confusion"):
        print(f"  {c}：{'通る' if naive_verify.naive_verify(d['cases'][c]['token'], d['k1_pem']) else '断る'}")
    print("\n[漏れたときに使える時間]")
    print(f"  1 年ごとに作り直すアクセスキー（作って 100 日目に漏れた）：{trust.exposure_hours(2400, rotate_every=24 * 365)} 時間")
    print(f"  OIDC で受け取った 1 時間の資格情報（15 分目に漏れた）：{trust.exposure_hours(0.25, expires_at=1)} 時間")


if __name__ == "__main__":
    main()
