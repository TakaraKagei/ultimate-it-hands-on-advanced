"""A01-DEVOPS-002-H2 のチェック内容。fixtures/ci_measured.json は、コンテナで本当に測ったテストの時間。"""

import json

from helpers import TARGET, load

M = json.loads((TARGET / "fixtures" / "ci_measured.json").read_text())
TM = {f: v["seconds"] for f, v in M["serial"]["files"].items()}


def test_1_分ける():
    s = load("shard")
    assert s.naive(["c", "a", "b", "d", "e"], 2) == [["a", "b"], ["c", "d", "e"]]
    assert s.lpt({"a": 5, "b": 4, "c": 3, "d": 3}, 2) == [["a", "d"], ["b", "c"]]
    assert s.makespan(s.naive(sorted(TM), 4), TM) == 32.55
    assert s.makespan(s.lpt(TM, 4), TM) == 23.75
    assert sorted(sum(s.lpt(TM, 4), [])) == sorted(TM)


def test_2_キャッシュ():
    s = load("shard")
    lock = (TARGET / "project" / "requirements.lock").read_bytes()
    assert s.cache_key("deps-", lock) == M["build_miss"]["key"] == "deps-225545d79512a253"
    caches = [{"key": "deps-3.14-aaa", "created": 1, "branch": "main"}, {"key": "deps-3.14-bbb", "created": 5, "branch": "main"},
              {"key": "deps-3.14-ccc", "created": 9, "branch": "other"}, {"key": "deps-3.14-ddd", "created": 3, "branch": "feat"}]
    assert s.restore("deps-3.14-aaa", [], caches, "feat") == "deps-3.14-aaa"
    assert s.restore("deps-3.14-zzz", ["deps-3.14-"], caches, "feat") == "deps-3.14-bbb", "ほかのブランチ（other）のものは使えない"
    assert s.restore("deps-3.14-zzz", ["deps-3.13-"], caches, "feat") is None


def test_3_必須のチェック():
    s = load("shard")
    assert s.pending(["ci / all (ubuntu-latest, 3.14)", "docs-lint"], ["docs-lint"]) == ["ci / all (ubuntu-latest, 3.14)"]
    assert s.pending(["ci / ok"], ["ci / ok", "ci / lint"]) == []
