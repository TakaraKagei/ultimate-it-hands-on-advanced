"""A01-CLOUD-002-H1 のチェック内容。最後のテストは、AWS の公式のシミュレーターの記録（fixtures/aws_sim.json）と比べる。"""

import json

from helpers import TARGET, load


def test_1_ワイルドカード():
    m = load("iam_match")
    assert m.like("arn:aws:s3:::b/*", "arn:aws:s3:::b/x/y.json")
    assert m.like("report-202?-*.csv", "report-2026-12.csv")
    assert not m.like("report-202?-*.csv", "report-20261-12.csv"), "? はちょうど1文字"
    assert not m.like("s3:Get*", "S3:getobject") and m.like("s3:Get*", "S3:getobject", ignore_case=True)
    assert m.like("a.b", "a.b") and not m.like("a.b", "axb"), "* と ? 以外の文字は、そのまま比べる"


def test_2_変数():
    m = load("iam_match")
    ctx = {"aws:username": "yamada", "aws:PrincipalTag/team": "ops"}
    assert m.substitute("home/${aws:username}/*", ctx) == "home/yamada/*"
    assert m.substitute("komorebi-${aws:PrincipalTag/team}", ctx) == "komorebi-ops"
    assert m.substitute("x/${aws:PrincipalTag/none}", ctx) is None


def test_3_条件():
    m = load("iam_match")
    c = {"aws:SourceIp": "203.0.113.10", "aws:TagKeys": ["team", "owner"], "n": "50",
         "aws:CurrentTime": "2026-12-26T10:00:00Z", "aws:SecureTransport": "true"}
    assert m.cond("IpAddress", "aws:SourceIp", ["192.0.2.0/24", "203.0.113.0/24"], c), "値どうしは OR"
    assert m.cond("NotIpAddress", "aws:SourceIp", "192.0.2.0/24", c)
    assert not m.cond("StringNotEquals", "k", ["a", "b"], {"k": "b"}) and m.cond("StringNotEquals", "k", ["a", "b"], {"k": "c"}), "否定は NOR"
    assert not m.cond("Bool", "aws:MultiFactorAuthPresent", "false", c), "キーがない → 偽"
    assert m.cond("BoolIfExists", "aws:MultiFactorAuthPresent", "false", c), "IfExists はキーがない → 真"
    assert m.cond("StringNotEquals", "aws:PrincipalTag/team", "ops", c), "否定の演算子はキーがない → 真"
    assert m.cond("Null", "aws:RequestTag/team", "true", c) and not m.cond("Null", "aws:SourceIp", "true", c)
    assert not m.cond("ForAllValues:StringEquals", "aws:TagKeys", ["team", "env"], c)
    assert m.cond("ForAllValues:StringEquals", "aws:NoKeys", ["team"], c), "ForAllValues はキーがない → 真"
    assert m.cond("ForAnyValue:StringEquals", "aws:TagKeys", ["team"], c)
    assert not m.cond("ForAnyValue:StringEquals", "aws:NoKeys", ["team"], c)
    assert m.cond("NumericLessThanEquals", "n", "100", c) and not m.cond("NumericGreaterThan", "n", "100", c)
    assert m.cond("DateLessThan", "aws:CurrentTime", "2027-01-01T00:00:00Z", c)
    assert m.conditions({"Bool": {"aws:SecureTransport": "true"}, "IpAddress": {"aws:SourceIp": "203.0.113.0/24"}}, c)
    assert not m.conditions({"Bool": {"aws:SecureTransport": "true"}, "IpAddress": {"aws:SourceIp": "192.0.2.0/24"}}, c), "演算子どうしは AND"


def test_4_文():
    m = load("iam_match")
    req = {"action": "ec2:TerminateInstances", "resource": "*", "context": {}}
    assert m.statement_applies({"Effect": "Allow", "NotAction": "iam:*", "Resource": "*"}, req), "NotAction は、書いていない全部"
    assert not m.statement_applies({"Effect": "Allow", "NotAction": ["iam:*", "ec2:*"], "Resource": "*"}, req)
    r2 = {"action": "s3:GetObject", "resource": "arn:aws:s3:::b/secret/a", "context": {}}
    assert not m.statement_applies({"Effect": "Allow", "Action": "s3:*", "NotResource": "arn:aws:s3:::b/secret/*"}, r2)
    r3 = {"action": "s3:PutObject", "resource": "arn:aws:s3:::b/home/sato/m", "context": {"aws:username": "yamada"}}
    assert not m.statement_applies({"Effect": "Allow", "Action": "s3:*", "Resource": "arn:aws:s3:::b/home/${aws:username}/*"}, r3)


def test_5_AWSと同じ判定():
    """ID ベースの方針だけの例を、Deny があれば明示的な拒否・Allow があれば許可・なければ暗黙の拒否、で判定して比べる。"""
    m = load("iam_match")
    fx = TARGET / "fixtures"
    cases = json.loads((fx / "cases.json").read_text(encoding="utf-8"))["cases"]
    sim = json.loads((fx / "aws_sim.json").read_text(encoding="utf-8"))["decisions"]
    n = 0
    for c in cases:
        if set(c["policies"]) != {"identity"}:
            continue
        effs = [s["Effect"] for p in c["policies"]["identity"] for s in p["Statement"] if m.statement_applies(s, c["request"])]
        mine = "explicitDeny" if "Deny" in effs else "allowed" if "Allow" in effs else "implicitDeny"
        assert mine == sim[c["id"]], f"{c['id']} {c['note']}：自分 {mine}／AWS {sim[c['id']]}"
        n += 1
    assert n == 37
