"""A01-CLOUD-003-H2 のチェック内容。フローログは、自分の layers.py で記録したパケットから作る。"""

import json

from helpers import TARGET, load

FX = TARGET / "fixtures"


def records(acl):
    lay, d = load("layers"), load("detect")
    pk = json.loads((FX / "packets.json").read_text())
    R = json.loads((FX / "rules.json").read_text())
    return [d.parse(x) for x in lay.flow_records(pk, lay.run(pk, R["sg_web"], R[acl], R["local"]))]


def raises(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


def test_1_読む():
    d = load("detect")
    r = d.parse("2 111122223333 eni-0a1b2c3d4e5f60718 203.0.113.12 172.31.16.139 0 0 1 4 336 1432917027 1432917142 ACCEPT OK")
    assert r["srcaddr"] == "203.0.113.12" and r["packets"] == 4 and r["bytes"] == 336 and r["end"] == 1432917142
    assert r["action"] == "ACCEPT" and r["log-status"] == "OK" and r["account-id"] == "111122223333"
    assert raises(lambda: d.parse("2 x y"))


def test_2_調べる():
    d = load("detect")
    y, f = records("nacl_yamada"), records("nacl_fixed")
    assert d.summary(f)["REJECT"] == {"records": 120, "packets": 123, "bytes": 7356}
    assert d.port_scans(f) == {"203.0.113.66": 120}
    assert d.port_scans(y) == {"10.0.1.10": 187, "203.0.113.66": 119}, "返事が拒否されると、自分がポートを調べているように見える"
    assert d.top_sources(f, 1, "REJECT") == [("203.0.113.66", 7356)]
    assert d.top_sources(y, 1, "REJECT")[0][0] == "10.0.1.10"


def test_3_WAF():
    d = load("detect")
    R = json.loads((FX / "rules.json").read_text())
    http = sorted(json.loads((FX / "http_log.json").read_text()), key=lambda q: q["t"])
    out = d.waf(http, R["waf"])
    by = {}
    for q, r in zip(http, out):
        k = (q["ip"], r["action"], r["rule"])
        by[k] = by.get(k, 0) + 1
    assert by[("192.0.2.99", "Block", "LoginRate")] == 130 and by[("192.0.2.99", "Allow", None)] == 20
    assert by[("203.0.113.77", "Block", "BadInputs")] == 3
    assert by[("198.51.100.20", "Allow", None)] == 15
    assert sum("ScriptUa" in r["counted"] for r in out) == 20, "止まったあとのルールは数えない"
    y = d.waf(http, R["waf_yamada"])
    assert all(r["rule"] == "AllowTop" for r in y), "パスに / を含む ＝ 全部"


def test_4_設定の誤り():
    d = load("detect")
    base = {"default": "Allow", "rules": [{"name": "R", "priority": 1, "action": "Block", "statement": {"rate": {"limit": 5, "window": 60}}}]}
    assert raises(lambda: d.waf([], base)), "上限は 10 以上"
    base["rules"][0]["statement"]["rate"] = {"limit": 100, "window": 30}
    assert raises(lambda: d.waf([], base)), "窓は 60・120・300・600 秒"
    base["rules"][0]["statement"]["rate"]["window"] = 300
    base["rules"][0]["action"] = "Allow"
    assert raises(lambda: d.waf([], base)), "レートベースに Allow は使えない"
    base["rules"][0]["action"] = "Block"
    assert d.waf([], base) == []
