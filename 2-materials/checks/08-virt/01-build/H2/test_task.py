"""A01-VIRT-001-H2 のチェック内容。fixtures/cgroup_samples.json は、実験室で cpu.max を変えて2秒ずつ動かしたときの cpu.stat。"""

import json

from helpers import TARGET, load


def samples():
    return json.loads((TARGET / "fixtures" / "cgroup_samples.json").read_text(encoding="utf-8"))


def test_1_読む():
    c = load("cgroup")
    assert c.parse_kv("usage_usec 10\nnr_periods 2\n") == {"usage_usec": 10, "nr_periods": 2}
    assert c.parse_cpu_max("20000 100000") == (20000, 100000)
    assert c.parse_cpu_max("max 100000") == (None, 100000)
    assert c.cpu_limit("150000 100000") == 1.5 and c.cpu_limit("max 100000") is None
    assert c.oom_killed("low 0\nhigh 0\nmax 35\noom 1\noom_kill 1\noom_group_kill 0\n")
    assert not c.oom_killed("low 0\nmax 3\noom_kill 0\n")


def test_2_計画():
    c = load("cgroup")
    assert c.plan(memory_mb=64, cpus=0.2, pids=16) == {"memory.max": "67108864", "cpu.max": "20000 100000", "pids.max": "16"}
    assert c.plan() == {"memory.max": "max", "cpu.max": "max 100000", "pids.max": "max"}
    assert c.plan(cpus=1.5, period_us=50000)["cpu.max"] == "75000 50000"
    assert c.docker_flags(memory_mb=64, cpus=0.2, pids=16) == ["--memory=64m", "--cpus=0.2", "--pids-limit=16"]
    assert c.docker_flags(cpus=2) == ["--cpus=2"]


def test_3_本物の記録():
    c = load("cgroup")
    s = samples()
    free = c.throttle(s["max"]["before"], s["max"]["after"])
    assert free["throttled"] == 0 and 1.9 < free["usage_sec"] < 2.1
    t = c.throttle(s["20pct"]["before"], s["20pct"]["after"])
    assert t["periods"] >= 19 and t["ratio"] == 1.0, "どの区切り（0.1秒）でも、割り当てを使い切って止められた"
    assert abs(t["usage_sec"] - c.expected_usage("20000 100000", 1, 2)) < 0.08
    t2 = c.throttle(s["50pct_2procs"]["before"], s["50pct_2procs"]["after"])
    assert abs(t2["usage_sec"] - c.expected_usage("50000 100000", 2, 2)) < 0.15, "2つのプロセスでも、合わせて 0.5 CPU"


def test_4_見積もり():
    c = load("cgroup")
    assert c.expected_usage("max 100000", 2, 3) == 6
    assert c.expected_usage("150000 100000", 4, 2) == 3.0
    assert c.expected_usage("150000 100000", 1, 2) == 2


def test_5_作業の数():
    c = load("cgroup")
    assert c.workers("20000 100000", 2) == 1, "中から見える CPU は2つでも、使えるのは 0.2"
    assert c.workers("150000 100000", 8) == 2
    assert c.workers("max 100000", 8) == 8
    assert c.workers("800000 100000", 4) == 4
