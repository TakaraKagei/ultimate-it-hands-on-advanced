"""A01-CLOUD-003-H1 のチェック内容。fixtures/packets.json は、実験で記録した本物のパケット。"""

import json

from helpers import TARGET, load

FX = TARGET / "fixtures"


def data():
    return json.loads((FX / "packets.json").read_text()), json.loads((FX / "rules.json").read_text())


def P(src, sport, dst, dport, proto=6, t=0.0, b=60):
    return {"src": src, "sport": sport, "dst": dst, "dport": dport, "proto": proto, "t": t, "bytes": b, "flags": ""}


def test_1_ルール():
    m = load("layers")
    _, R = data()
    web = P("198.51.100.20", 50000, "10.0.1.10", 80)
    assert m.rule_matches({"proto": 6, "from": 80, "to": 80, "cidr": "0.0.0.0/0"}, web, web["src"])
    assert not m.rule_matches({"proto": 17, "from": 80, "to": 80, "cidr": "0.0.0.0/0"}, web, web["src"])
    assert m.rule_matches({"proto": 1, "cidr": "198.51.100.0/24"}, P("198.51.100.20", 0, "10.0.1.10", 0, proto=1), "198.51.100.20")
    scan80 = P("203.0.113.66", 40000, "10.0.1.10", 80)
    assert m.nacl_decide(R["nacl_yamada"], "inbound", scan80, R["local"]) == ("allow", 100), "番号の小さいルールが先に当たる"
    assert m.nacl_decide(R["nacl_fixed"], "inbound", scan80, R["local"]) == ("deny", 50)
    reply = P("10.0.1.10", 80, "198.51.100.20", 50000)
    assert m.nacl_decide(R["nacl_yamada"], "outbound", reply, R["local"]) == ("deny", "*"), "返事は相手の一時的なポートへ"
    assert m.sg_allows(R["sg_web"], "inbound", web) and not m.sg_allows(R["sg_web"], "inbound", P("198.51.100.20", 5, "10.0.1.10", 22))


def test_2_ステートフルとステートレス():
    m = load("layers")
    _, R = data()
    pk = [P("198.51.100.20", 50000, "10.0.1.10", 80, t=1), P("10.0.1.10", 80, "198.51.100.20", 50000, t=1.1),
          P("198.51.100.20", 50001, "10.0.1.10", 22, t=2), P("10.0.1.10", 22, "198.51.100.20", 50001, t=2.1)]
    assert m.run(pk, R["sg_web"], R["nacl_fixed"], R["local"]) == ["ACCEPT", "ACCEPT", "REJECT", None]
    assert m.run(pk, R["sg_web"], R["nacl_yamada"], R["local"]) == ["ACCEPT", "REJECT", "REJECT", None], "SG は返事を通すが、ACL は返事も調べる"


def test_3_記録したパケット():
    m = load("layers")
    pk, R = data()
    y = m.run(pk, R["sg_web"], R["nacl_yamada"], R["local"])
    f = m.run(pk, R["sg_web"], R["nacl_fixed"], R["local"])
    assert len(y) == len(pk)
    assert sum(a == "REJECT" and p["src"] == "10.0.1.10" for p, a in zip(pk, y)) == 1067
    assert sum(a == "REJECT" for a in f) == 123 and all(p["src"] == "203.0.113.66" for p, a in zip(pk, f) if a == "REJECT")


def test_4_フローログ():
    m = load("layers")
    pk = [P("198.51.100.20", 0, "10.0.1.10", 0, proto=1, t=100.2, b=84), P("10.0.1.10", 0, "198.51.100.20", 0, proto=1, t=100.3, b=84),
          P("198.51.100.20", 0, "10.0.1.10", 0, proto=1, t=101.9, b=84), P("10.0.1.10", 0, "198.51.100.20", 0, proto=1, t=102.0, b=84),
          P("198.51.100.20", 0, "10.0.1.10", 0, proto=1, t=900.0, b=84)]
    rows = m.flow_records(pk, ["ACCEPT", "REJECT", "ACCEPT", "REJECT", "ACCEPT"])
    assert rows == [
        "2 111122223333 eni-0a1b2c3d4e5f60718 10.0.1.10 198.51.100.20 0 0 1 2 168 100 102 REJECT OK",
        "2 111122223333 eni-0a1b2c3d4e5f60718 198.51.100.20 10.0.1.10 0 0 1 2 168 100 101 ACCEPT OK",
        "2 111122223333 eni-0a1b2c3d4e5f60718 198.51.100.20 10.0.1.10 0 0 1 1 84 900 900 ACCEPT OK"]
    assert m.flow_records(pk, [None] * 5) == []
    big, R = data()
    assert len(m.flow_records(big, m.run(big, R["sg_web"], R["nacl_yamada"], R["local"]))) == 493
