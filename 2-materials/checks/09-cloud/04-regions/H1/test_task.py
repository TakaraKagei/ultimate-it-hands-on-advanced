"""A01-CLOUD-004-H1 のチェック内容。"""

import json

import yaml

from helpers import TARGET, load

FX = TARGET / "fixtures"


def net():
    return json.loads((FX / "network.json").read_text(encoding="utf-8"))


def test_1_SCPの道筋():
    p = load("plan")
    org = yaml.safe_load((FX / "org.yaml").read_text(encoding="utf-8"))
    assert p.scp_path(org, "orders-prod") == [("Root", ["FullAWSAccess"]), ("Workloads", ["DenyLeaveOrg", "OnlyTokyoAndVirginia"]),
                                              ("Prod", ["ProtectLogs", "DenyIamUserKeys"]), ("account", [])]
    assert [n for n, _ in p.scp_path(org, "log-archive")] == ["Root", "Security", "account"]


def test_2_アドレスの割り当て():
    p = load("plan")
    got = p.allocate(**net()["plan_requests"])
    assert got == {"orders-prod": "10.16.0.0/16", "orders-stg": "10.17.128.0/17", "orders-dev": "10.17.0.0/17",
                   "shared-services": "10.18.0.0/20", "network": "10.18.16.0/22"}
    assert list(got) == ["orders-prod", "orders-stg", "orders-dev", "shared-services", "network"], "requests の順で返す"
    try:
        p.allocate("10.0.0.0/24", [["a", 25], ["b", 25], ["c", 25]])
        assert False, "入らないときは ValueError"
    except ValueError:
        pass
    assert p.overlaps(net()["yamada_cidrs"]) == [("tokyo/analytics", "tokyo/shared"), ("tokyo/orders-dev", "tokyo/orders-prod"),
                                                 ("tokyo/orders-dev", "virginia/orders-dr"), ("tokyo/orders-prod", "virginia/orders-dr")]


def test_3_経路():
    p = load("plan")
    t = net()["tgw"]
    assert p.table_of(t, "dev") == "rt-nonprod"
    assert p.lookup(t, "prod", "10.17.128.5") == ("blackhole", "10.17.0.0/16")
    assert p.lookup(t, "prod", "10.32.1.1") == ("peer-virginia", "10.32.0.0/12")
    assert p.lookup(t, "dev", "10.32.1.1") == (None, None)
    assert p.lookup(t, "shared", "10.16.3.4") == ("prod", "10.16.0.0/16")
    t2 = {"attachments": {"a": {"cidr": "10.0.0.0/16", "type": "vpc"}, "b": {"cidr": "10.0.0.0/16", "type": "vpc"}},
          "tables": {"x": {"associations": ["a", "b"], "propagations": ["a"], "static": [{"cidr": "10.0.0.0/16", "target": "b"}]}}}
    assert p.lookup(t2, "a", "10.0.0.5") == ("b", "10.0.0.0/16"), "同じ宛先なら静的な経路が優先"


def test_4_つながるか():
    p = load("plan")
    m = p.matrix(net()["tgw"])
    assert not m[("prod", "dev")] and not m[("dev", "prod")] and not m[("stg", "prod")]
    assert m[("dev", "shared")] and m[("prod", "shared")] and m[("prod", "peer-virginia")]
    assert sum(m.values()) == 18
    y = p.matrix(net()["tgw_yamada"])
    assert y[("dev", "prod")] and not y[("prod", "peer-virginia")], "ピアリングは経路を伝えられない"
    assert sum(y.values()) == 20
