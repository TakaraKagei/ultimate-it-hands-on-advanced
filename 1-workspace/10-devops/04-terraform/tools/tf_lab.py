"""10-04 の実験：コピーした設定を、本物の terraform でモジュールにまとめ、計画（plan）がどう変わるかを記録する。

    python 10-devops/04-terraform/tools/tf_lab.py

1. before/（環境ごとにコピーした設定）を、3 つの環境で apply する（状態は out/ の中のファイル）
2. その状態のまま、after/（モジュール）に切りかえて plan する
   nomoved：moved ブロックなし ／ moved：あり ／ fixed：あり + fixtures/fixes.json の値
3. moved を apply したあと、もう一度 plan して、差がないことを確かめる
使うのは terraform に組みこみの terraform_data だけ（プロバイダーのダウンロードもクラウドも使わない）。
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

L = Path(__file__).resolve().parent.parent
OUT = L / "out"
ENVS = ["dev", "stg", "prod"]


def tf(cwd, *args, ok=(0,)):
    r = subprocess.run(["terraform", *args, "-no-color"], cwd=cwd, capture_output=True, text=True)
    if r.returncode not in ok:
        raise RuntimeError(f"terraform {' '.join(args)}: {r.stderr[-800:]}")
    return r


def trim(plan):
    keep = []
    for rc in plan.get("resource_changes", []):
        c = rc["change"]
        keep.append({k: rc[k] for k in ("address", "previous_address", "type", "name", "index", "action_reason") if k in rc}
                    | {"actions": c["actions"], "before": (c.get("before") or {}).get("input"), "after": (c.get("after") or {}).get("input")})
    return {"format_version": plan["format_version"], "terraform_version": plan["terraform_version"], "resource_changes": keep}


def plan(cwd):
    r = tf(cwd, "plan", "-input=false", "-detailed-exitcode", "-out=plan.bin", ok=(0, 2))
    js = json.loads(tf(cwd, "show", "-json", "plan.bin").stdout)
    return r.returncode, trim(js)


def variant(env, name, moved=True, fixes=None):
    d = OUT / name / "envs" / env
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(L / "after" / "envs" / env, d)
    if not (OUT / name / "modules").exists():
        shutil.copytree(L / "after" / "modules", OUT / name / "modules")
    if not moved:
        p = d / "main.tf"
        p.write_text(re.sub(r"moved \{.*?\n\}\n", "", p.read_text(), flags=re.S))
    if fixes:
        tv = d / "terraform.tfvars"
        lines = []
        for line in tv.read_text().splitlines():
            k = line.split("=")[0].strip()
            if k in fixes:
                v = fixes[k]
                line = f'{k:<11} = {json.dumps(v) if isinstance(v, str) and not v.startswith("{") else v}'
            lines.append(line)
        tv.write_text("\n".join(lines) + "\n")
    shutil.copy(OUT / "before" / env / "terraform.tfstate", d / "terraform.tfstate")
    tf(d, "init", "-input=false")
    return d


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    fixes = json.loads((L / "fixtures" / "fixes.json").read_text())
    res = {"terraform": tf(L, "version").stdout.splitlines()[0], "plans": {}, "exitcodes": {}}
    for env in ENVS:
        d = OUT / "before" / env
        shutil.copytree(L / "before" / "envs" / env, d)
        tf(d, "init", "-input=false")
        tf(d, "apply", "-input=false", "-auto-approve")
        for name, kw in [("nomoved", {"moved": False}), ("moved", {}), ("fixed", {"fixes": fixes.get(env)})]:
            vd = variant(env, name, **kw)
            code, p = plan(vd)
            res["plans"][f"{name}/{env}"] = p
            res["exitcodes"][f"{name}/{env}"] = code
        vd = OUT / "moved" / "envs" / env
        tf(vd, "apply", "-input=false", "-auto-approve", "plan.bin")
        code, _ = plan(vd)
        res["exitcodes"][f"after_apply/{env}"] = code
    (L / "fixtures" / "plans.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    shutil.rmtree(OUT, ignore_errors=True)
    for k, v in res["exitcodes"].items():
        acts = {}
        for rc in res["plans"].get(k, {}).get("resource_changes", []):
            a = "+".join(rc["actions"]) + ("（引っ越し）" if "previous_address" in rc else "")
            acts[a] = acts.get(a, 0) + 1
        print(f"{k:16} 終了コード {v}  {acts}")


if __name__ == "__main__":
    main()
