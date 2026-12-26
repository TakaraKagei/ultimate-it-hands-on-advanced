"""A01-CLOUD-002-H2 のチェック内容。49通りすべてを、AWS の公式のシミュレーターの記録と比べる。"""

import json

from helpers import TARGET, load

FX = TARGET / "fixtures"


def cases():
    return {c["id"]: c for c in json.loads((FX / "cases.json").read_text(encoding="utf-8"))["cases"]}


def test_1_AWSと同じ判定():
    e = load("iam_eval")
    sim = json.loads((FX / "aws_sim.json").read_text(encoding="utf-8"))["decisions"]
    for cid, c in cases().items():
        r = e.evaluate(c["request"], c["policies"])
        assert r["decision"] == sim[cid], f"{cid} {c['note']}：自分 {r['decision']}／AWS {sim[cid]}"


def test_2_どこで決まったか():
    e = load("iam_eval")
    cs = cases()
    want = {"c39": ("explicitDeny", "resource"), "c47": ("explicitDeny", "scp"), "c48": ("implicitDeny", "scp"),
            "c43": ("implicitDeny", "boundary"), "c38": ("allowed", "resource"), "c41": ("implicitDeny", "identity"),
            "c42": ("implicitDeny", "resource"), "c49": ("implicitDeny", "identity")}
    for cid, (dec, by) in want.items():
        r = e.evaluate(cs[cid]["request"], cs[cid]["policies"])
        assert (r["decision"], r["by"]) == (dec, by), f"{cid} {cs[cid]['note']}：{r}"
    assert e.evaluate(cs["c39"]["request"], cs["c39"]["policies"])["sids"] == ["DenyHttp"]


def test_3_権限の広さ():
    e = load("iam_eval")
    yp = json.loads((FX / "yamada_policies.json").read_text(encoding="utf-8"))
    items = [tuple(line.split()) for line in (FX / "actions.txt").read_text().splitlines() if line and not line.startswith("#")]
    req = {"principal": "arn:aws:iam::111122223333:role/order-app", "principal_account": "111122223333",
           "action": "", "resource": "*", "resource_account": "111122223333", "context": {}}
    wide = e.allowed_actions(req, {"identity": [yp["app_role"]]}, items)
    assert len(wide) == 26 and "cloudtrail:StopLogging" in wide and "iam:PassRole" not in wide
    assert e.allowed_actions(req, {"identity": [yp["app_role_fixed"]]}, items) == [
        "s3:GetObject", "s3:PutObject", "dynamodb:GetItem", "dynamodb:PutItem", "logs:PutLogEvents"]


def test_4_外への許可():
    e = load("iam_eval")
    yp = json.loads((FX / "yamada_policies.json").read_text(encoding="utf-8"))
    assert e.external_access(yp["bucket"], "111122223333") == [
        ("ForCdn", "*", False), ("Partner", "*", True), ("Backup", "777788889999", False)]
