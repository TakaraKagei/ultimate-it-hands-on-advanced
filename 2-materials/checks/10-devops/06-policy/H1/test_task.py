"""A01-DEVOPS-006-H1 のチェック内容。inputs/ のワークフローと、10-04 の実験の計画を調べる。"""

import sys

import yaml

from helpers import TARGET, load

sys.path.insert(0, str(TARGET / "tools"))
import inputs  # noqa: E402

RULES = yaml.safe_load((TARGET / "policies" / "rules.yaml").read_text())
EX = yaml.safe_load((TARGET / "policies" / "exceptions.yaml").read_text())
ITEMS = {i["name"]: i for i in inputs.load_inputs()}


def test_1_道をたどる():
    e = load("engine")
    doc = {"jobs": {"a": {"steps": [{"uses": "x"}, {"run": "y"}]}, "b": {"steps": [{"uses": "z"}]}}}
    assert e.walk(doc, "jobs.*.steps.*.uses") == [("jobs.a.steps.0.uses", "x"), ("jobs.b.steps.0.uses", "z")]
    assert e.walk(doc, "jobs.a.steps.1.run") == [("jobs.a.steps.1.run", "y")]
    assert e.walk(doc, "nothing.*") == [] and e.walk(doc, "") == [("", doc)]
    assert e.holds({"path": "on", "has": "pull_request_target"}, {"on": {"pull_request_target": {}}}, {})
    assert e.holds({"path": "on", "not_has": "pull_request_target"}, {"on": ["push"]}, {})
    assert e.holds({"path": "$meta.env", "eq": "prod"}, {}, {"env": "prod"})
    assert e.holds({"path": "x", "not_match": "a"}, {}, {}), "ない値は not_match に合う"


def test_2_調べる():
    e = load("engine")
    got = {n: sorted({f["rule"] for f in e.evaluate(RULES, it)}) for n, it in ITEMS.items()}
    assert got["ci.yml"] == [] and got["label.yml"] == [] and got["deploy.yml"] == []
    assert got["ci_yamada.yml"] == ["wf-permissions-set", "wf-pin-sha"]
    assert got["pr_check_yamada.yml"] == ["wf-permissions-set", "wf-prt-no-head-checkout"]
    assert got["release_yamada.yml"] == ["wf-no-secret-in-run", "wf-no-write-all", "wf-pin-sha"]
    assert got["plan:moved/prod"] == [] and got["plan:fixed/stg"] == ["tf-db-no-replace"]
    pins = [f["path"] for f in e.evaluate(RULES, ITEMS["ci_yamada.yml"]) if f["rule"] == "wf-pin-sha"]
    assert pins == ["jobs.test.steps.0.uses", "jobs.test.steps.1.uses"]
    assert len(e.evaluate(RULES, ITEMS["plan:nomoved/prod"])) == 8


def test_3_決める():
    e = load("engine")
    res, st = e.decide(e.evaluate(RULES, ITEMS["release_yamada.yml"]), EX, "2026-12-26")
    assert res == "fail"
    assert {(s["rule"], s["state"]) for s in st} == {("wf-no-write-all", "fail"), ("wf-pin-sha", "waived"), ("wf-no-secret-in-run", "fail")}
    assert e.decide(e.evaluate(RULES, ITEMS["plan:fixed/stg"]), EX, "2026-12-26")[0] == "pass"
    assert e.decide(e.evaluate(RULES, ITEMS["plan:fixed/stg"]), EX, "2027-01-01")[0] == "fail", "期限が切れたら通さない"
    assert e.decide([{"rule": "r", "level": "advisory", "target": "t"}], [], "2026-12-26")[0] == "warn"
    assert (e.exit_code("warn"), e.exit_code("fail"), e.exit_code("warn", True), e.exit_code("fail", True)) == (0, 1, 1, 2)
    assert e.stale(EX, "2026-12-26", RULES) == [("wf-no-write-all", "release_yamada.yml", "hard"), ("wf-permissions-set", "ci_yamada.yml", "expired")]
