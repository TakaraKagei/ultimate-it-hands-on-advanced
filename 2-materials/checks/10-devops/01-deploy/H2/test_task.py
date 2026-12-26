"""A01-DEVOPS-001-H2 のチェック内容。fixtures/deploy_log.json は、nginx の前で本当にデプロイしたときの要求の記録。"""

from helpers import TARGET, load

LOG = TARGET / "fixtures" / "deploy_log.json"


def rows(run):
    return load("canary").load(LOG, run)


def test_1_集計():
    c = load("canary")
    r = rows("canary_bad")
    assert c.pct([5, 1, 3, 2, 4], 50) == 3 and c.pct([], 95) is None
    v2 = c.stats(r, "v2")
    assert (v2["n"], v2["errors"], v2["rate"]) == (1420, 116, 0.0817)
    assert c.stats(r, "v1")["errors"] == 0
    assert c.stats(rows("canary_slow"), "v2")["p95"] == 107.2


def test_2_判定():
    c = load("canary")
    assert c.z_score(5, 39, 0, 761) > 9
    assert c.z_score(0, 10, 0, 10) == 0.0
    a = {"n": 10, "errors": 3, "p95": 50}
    b = {"n": 500, "errors": 0, "p95": 48}
    assert c.judge(a, b) == ("wait", "samples")
    assert c.judge({"n": 40, "errors": 5, "p95": 48}, b) == ("fail", "errors")
    assert c.judge({"n": 40, "errors": 0, "p95": 70}, b) == ("fail", "latency")
    assert c.judge({"n": 40, "errors": 0, "p95": 49}, b) == ("pass", "ok")


def test_3_自動のカナリア():
    c = load("canary")
    a = c.auto_canary(rows("canary_bad"))
    assert a == {"stopped_at": 5.11, "reason": "errors", "failed_requests": 5, "failed_users": 4, "total_failed": 116}
    assert c.auto_canary(rows("canary_slow"))["reason"] == "latency"
    assert c.auto_canary(rows("bigbang_bad"))["stopped_at"] is None, "一気に入れかえると、比べる相手がいない"
    assert c.sticky(rows("canary_bad")) == 0
    assert c.sticky(rows("bluegreen")) == 20, "戻したときだけ、新しい版から古い版へ移る"
