"""A01-SEC-001-H1 の模範解答：データの流れ図（DFD）を点検し、STRIDE で脅威を数え上げる。

STRIDE を要素の種類ごとに当てる（このレッスンの決まり。考える手がかりで、これで全部ではない）：
- 外の人・会社（external）：S・R
- 処理（process）：S・T・R・I・D・E
- データを置く所（store）：T・I・D。記録の置き場（log: true）なら R も
- データの流れ（flow）：T・I・D（only_crossing なら、信頼の境界をまたぐ流れだけ）
"""

import yaml

STRIDE = {"S": "なりすまし", "T": "改ざん", "R": "否認", "I": "情報の漏えい", "D": "サービスの妨害", "E": "権限の昇格"}
PER_KIND = {"external": "SR", "process": "STRIDE", "store": "TID", "flow": "TID"}


def load(path):
    with open(path, encoding="utf-8") as f:
        m = yaml.safe_load(f)
    return {"elements": m.get("elements") or [], "boundaries": m.get("boundaries") or [], "flows": m.get("flows") or []}


def validate(model):
    """問題の一覧 [(種類, id)]（見つけた順）。種類は次のとおり。
    duplicate：要素と流れを通して、同じ id が2回目以降に出た
    unknown：流れの from・to が、ない要素
    no_process：流れの両端のどちらも process でない（外と外・外と置き場・置き場と置き場は、処理を通す）
    sink：入る流れはあるが、出る流れのない process
    source：出る流れはあるが、入る流れのない process"""
    out, seen = [], set()
    kinds = {}
    for x in model["elements"] + model["flows"]:
        if x["id"] in seen:
            out.append(("duplicate", x["id"]))
        seen.add(x["id"])
    for e in model["elements"]:
        kinds.setdefault(e["id"], e["kind"])
    ins, outs = set(), set()
    for f in model["flows"]:
        bad = [end for end in (f["from"], f["to"]) if end not in kinds]
        for end in bad:
            out.append(("unknown", end))
        if not bad and "process" not in (kinds[f["from"]], kinds[f["to"]]):
            out.append(("no_process", f["id"]))
        outs.add(f["from"])
        ins.add(f["to"])
    for e in model["elements"]:
        if e["kind"] == "process":
            if e["id"] in ins and e["id"] not in outs:
                out.append(("sink", e["id"]))
            if e["id"] in outs and e["id"] not in ins:
                out.append(("source", e["id"]))
    return out


def zone(model, eid):
    """eid が入っている境界の id を、名前の順のタプルで。どこにも入っていなければ ()。"""
    return tuple(sorted(b["id"] for b in model["boundaries"] if eid in b.get("members", [])))


def crossing(model):
    """{流れの id: またぐ境界の id のリスト（名前の順）}。両端の zone が同じ流れは入れない。"""
    out = {}
    for f in model["flows"]:
        a, b = set(zone(model, f["from"])), set(zone(model, f["to"]))
        if a != b:
            out[f["id"]] = sorted(a ^ b)
    return out


def threats(model, only_crossing=True):
    """[{"id": "<要素か流れの id>-<文字>", "target", "kind", "stride", "category"}]。
    要素（書いた順）→ 流れ（書いた順）。1つの対象の中は STRIDE の順。"""
    out = []
    cross = crossing(model)
    for e in model["elements"]:
        letters = PER_KIND[e["kind"]] + ("R" if e["kind"] == "store" and e.get("log") else "")
        for c in "STRIDE":
            if c in letters:
                out.append({"id": f"{e['id']}-{c}", "target": e["id"], "kind": e["kind"], "stride": c, "category": STRIDE[c]})
    for f in model["flows"]:
        if only_crossing and f["id"] not in cross:
            continue
        for c in PER_KIND["flow"]:
            out.append({"id": f"{f['id']}-{c}", "target": f["id"], "kind": "flow", "stride": c, "category": STRIDE[c]})
    return out


def counts(ts):
    """{文字: 数}（STRIDE の6文字すべて。ないものは 0）。"""
    return {c: sum(1 for t in ts if t["stride"] == c) for c in "STRIDE"}
