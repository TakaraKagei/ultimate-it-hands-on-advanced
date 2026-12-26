"""A01-SEC-001-H2 のチェック内容。"""

import json

import yaml
from helpers import TARGET, load

TS = [{"id": i, "stride": i[-1]} for i in ["u-S", "u-R", "p-T", "p-E", "s-I"]]


def test_1_点と状態():
    r = load("risk")
    assert r.score("p-T", {"p-T": {"likelihood": 3, "impact": 2}}) == 6 and r.score("x-S", {}) == 1
    probes = [{"probe": "a", "threats": ["p-T", "zz-S"], "attack_worked": False},
              {"probe": "b", "threats": ["p-T"], "attack_worked": True},
              {"probe": "c", "threats": ["s-I"], "attack_worked": False}]
    assert r.status(TS, probes) == {"u-S": "untested", "u-R": "untested", "p-T": "confirmed", "p-E": "untested",
                                    "s-I": "blocked"}, "1つでも通れば confirmed。モデルにない id は無視"


def test_2_優先順位():
    r = load("risk")
    st = {"u-S": "untested", "u-R": "untested", "p-T": "confirmed", "p-E": "untested", "s-I": "blocked"}
    ratings = {"u-R": {"likelihood": 2, "impact": 2}, "s-I": {"likelihood": 3, "impact": 3}}
    assert r.prioritize(TS, ratings, st) == [("p-T", "confirmed", 1), ("u-R", "untested", 4), ("p-E", "untested", 1),
                                             ("u-S", "untested", 1), ("s-I", "blocked", 9)]


def test_3_人の一覧と比べる():
    r = load("risk")
    items = [{"title": "A", "element": "p", "stride": "T"}, {"title": "B", "element": "u", "stride": "I"},
             {"title": "C", "element": None, "stride": None}, {"title": "D", "element": "p", "stride": "T"}]
    assert r.coverage(items, TS) == {"matched": ["p-T"], "invalid": ["B", "C"], "missed": ["u-S", "u-R", "p-E", "s-I"]}


def test_4_本物の結果():
    r, d = load("risk"), load("dfd")
    ts = d.threats(d.load(TARGET / "model" / "dfd.yaml"))
    pr = json.loads((TARGET / "fixtures" / "probes.json").read_text(encoding="utf-8"))
    ratings = yaml.safe_load((TARGET / "fixtures" / "ratings.yaml").read_text(encoding="utf-8"))
    st = r.status(ts, pr["original"])
    assert sum(v == "confirmed" for v in st.values()) == 10 and st["db-T"] == "blocked"
    top = r.prioritize(ts, ratings, st)[:2]
    assert {t[0] for t in top} == {"f1-T", "provider-S"}, "攻撃が通り、点がいちばん高い2つ"
    cov = r.coverage(yaml.safe_load((TARGET / "review" / "yamada_threats.yaml").read_text(encoding="utf-8")), ts)
    assert cov["matched"] == ["api-D", "db-T", "f1-I"] and len(cov["invalid"]) == 2
    c = r.compare(pr["original"], pr["fixed"])
    assert c["still_open"] == [] and c["new"] == [] and len(c["fixed"]) == 8
    assert r.compare([{"probe": "x", "attack_worked": False}], [{"probe": "x", "attack_worked": True}]) == \
        {"fixed": [], "still_open": ["x"], "new": ["x"]}
