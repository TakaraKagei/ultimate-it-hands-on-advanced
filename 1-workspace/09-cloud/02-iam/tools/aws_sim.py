"""09-02 の実験（任意）：fixtures/cases.json の50通りを、AWS の公式のポリシーシミュレーター
（aws iam simulate-custom-policy）で判定し、結果を out/aws_sim.json に書く。

    python 09-cloud/02-iam/tools/aws_sim.py

- AWS CLI と、iam:SimulateCustomPolicy を許された認証情報が要る（ない人は、fixtures/aws_sim.json の記録を使う）
- シミュレーターは判定だけをし、操作もリソースの作成もしない。アカウントの番号は、架空のもの（111122223333 など）を使う
- 結果のファイルには、自分のアカウントの番号などを書かない
"""

import json
import subprocess
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
TYPES = {"aws:SourceIp": "ip", "aws:MultiFactorAuthPresent": "boolean", "aws:SecureTransport": "boolean",
         "aws:CurrentTime": "date", "s3:max-keys": "numeric", "aws:TagKeys": "stringList"}


def context_entries(ctx):
    out = []
    for k, v in ctx.items():
        vals = v if isinstance(v, list) else [v]
        out.append({"ContextKeyName": k, "ContextKeyValues": vals, "ContextKeyType": TYPES.get(k, "string")})
    return out


def simulate(case):
    r, p = case["request"], case["policies"]
    req = {"PolicyInputList": [json.dumps(x) for x in p["identity"]], "ActionNames": [r["action"]],
           "ResourceArns": [r["resource"]], "CallerArn": r["principal"],
           "ContextEntries": context_entries(r["context"])}
    if p.get("resource"):
        req["ResourcePolicy"] = json.dumps(p["resource"])
        req["ResourceOwner"] = f"arn:aws:iam::{r['resource_account']}:root"
    if p.get("boundary"):
        req["PermissionsBoundaryPolicyInputList"] = [json.dumps(p["boundary"])]
    if p.get("scp"):
        req["OrderedOrganizationPolicyInputList"] = [
            {"ServiceControlPolicyInputList": [json.dumps(x) for x in level]} for level in p["scp"]]
    out = subprocess.run(["aws", "iam", "simulate-custom-policy", "--cli-input-json", json.dumps(req), "--output", "json"],
                         capture_output=True, text=True)
    if out.returncode:
        return {"error": out.stderr.strip().splitlines()[-1][:200]}
    ev = json.loads(out.stdout)["EvaluationResults"][0]
    return {"decision": ev["EvalDecision"]}


def main():
    cases = json.loads((L / "fixtures" / "cases.json").read_text(encoding="utf-8"))["cases"]
    res = {}
    for c in cases:
        res[c["id"]] = simulate(c)
        print(c["id"], res[c["id"]], c["note"], flush=True)
    (L / "out").mkdir(exist_ok=True)
    (L / "out" / "aws_sim.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    if any("error" in v for v in res.values()):
        sys.exit(1)


if __name__ == "__main__":
    main()
