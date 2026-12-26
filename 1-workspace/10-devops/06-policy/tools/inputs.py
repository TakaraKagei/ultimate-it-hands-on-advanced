"""調べる対象を、同じ形の dict の一覧にする（最初からある）。

    load_inputs() -> [{"name": ..., "kind": "workflow" | "plan", "meta": {...}, "doc": {...}}]

ワークフローの YAML は、PyYAML がキーの on を True に変えてしまうので、"on" に戻す。
Terraform の計画は、10-04 の実験の記録（inputs/plans/plans_10-04.json）から取る。
記録は短くした形で、resource_changes の各要素に actions・before・after が直接入っている。
"""

import json
from pathlib import Path

import yaml

L = Path(__file__).resolve().parent.parent


def load_workflow(path):
    doc = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if True in doc:
        doc["on"] = doc.pop(True)
    return doc


def load_inputs():
    out = []
    for p in sorted((L / "inputs" / "workflows").glob("*.yml")):
        out.append({"name": p.name, "kind": "workflow", "meta": {}, "doc": load_workflow(p)})
    plans = json.loads((L / "inputs" / "plans" / "plans_10-04.json").read_text())["plans"]
    for key, plan in plans.items():
        case, env = key.split("/")
        out.append({"name": f"plan:{key}", "kind": "plan", "meta": {"env": env, "case": case}, "doc": plan})
    return out
