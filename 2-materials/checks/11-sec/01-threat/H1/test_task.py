"""A01-SEC-001-H1 のチェック内容。"""

from helpers import TARGET, load

SMALL = {
    "elements": [{"id": "u", "kind": "external"}, {"id": "p", "kind": "process"}, {"id": "q", "kind": "process"},
                 {"id": "s", "kind": "store"}, {"id": "log", "kind": "store", "log": True}],
    "boundaries": [{"id": "in", "members": ["p", "q", "s", "log"]}, {"id": "deep", "members": ["s"]}],
    "flows": [{"id": "a", "from": "u", "to": "p"}, {"id": "b", "from": "p", "to": "q"}, {"id": "c", "from": "q", "to": "s"},
              {"id": "d", "from": "q", "to": "log"}, {"id": "e", "from": "p", "to": "u"}],
}


def test_1_点検():
    d = load("dfd")
    assert d.validate(SMALL) == []
    bad = {"elements": SMALL["elements"] + [{"id": "z", "kind": "process"}],
           "boundaries": [], "flows": [{"id": "a", "from": "u", "to": "s"}, {"id": "a", "from": "p", "to": "x"},
                                       {"id": "b", "from": "z", "to": "p"}, {"id": "c", "from": "u", "to": "q"}]}
    assert d.validate(bad) == [("duplicate", "a"), ("no_process", "a"), ("unknown", "x"), ("sink", "q"), ("source", "z")], \
        "重複・ない要素・処理を通らない流れ・出るだけ・入るだけの処理"
    y = d.validate(d.load(TARGET / "review" / "yamada_dfd.yaml"))
    assert y == [("duplicate", "f1"), ("unknown", "payment"), ("no_process", "f3"), ("no_process", "f5"), ("sink", "mailer")]
    assert d.validate(d.load(TARGET / "model" / "dfd.yaml")) == []


def test_2_境界():
    d = load("dfd")
    assert d.zone(SMALL, "s") == ("deep", "in") and d.zone(SMALL, "u") == ()
    assert d.crossing(SMALL) == {"a": ["in"], "c": ["deep"], "e": ["in"]}, "両端の境界が違う流れだけ"


def test_3_STRIDE():
    d = load("dfd")
    ts = d.threats(SMALL)
    ids = [t["id"] for t in ts]
    assert ids[:2] == ["u-S", "u-R"], "外の人は S と R"
    assert ids[2:8] == [f"p-{c}" for c in "STRIDE"], "処理は6つ全部"
    assert [i for i in ids if i.startswith("s-")] == ["s-T", "s-I", "s-D"]
    assert [i for i in ids if i.startswith("log-")] == ["log-T", "log-R", "log-I", "log-D"], "記録の置き場は R も（STRIDE の順）"
    assert [i for i in ids if i[0] in "abcde" and i[1] == "-"] == ["a-T", "a-I", "a-D", "c-T", "c-I", "c-D", "e-T", "e-I", "e-D"]
    assert len(d.threats(SMALL, only_crossing=False)) == len(ts) + 6
    t = ts[0]
    assert set(t) >= {"id", "target", "kind", "stride", "category"} and t["category"] == "なりすまし"


def test_4_本物のモデル():
    d = load("dfd")
    m = d.load(TARGET / "model" / "dfd.yaml")
    ts = d.threats(m)
    assert len(ts) == 57 and len(d.threats(m, False)) == 60
    assert d.counts(ts) == {"S": 6, "T": 14, "R": 7, "I": 14, "D": 14, "E": 2}
    assert "f10" not in d.crossing(m), "API からメールの処理への流れは、境界をまたがない"
