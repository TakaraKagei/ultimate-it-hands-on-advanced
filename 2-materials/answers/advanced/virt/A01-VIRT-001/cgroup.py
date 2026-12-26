"""A01-VIRT-001-H2 の模範解答：cgroup v2 のファイルを書く計画と、測った値を読む道具。"""

import math

PERIOD = 100_000


def parse_kv(text):
    """"name 123" の行を {name: 123} に。"""
    out = {}
    for line in text.strip().splitlines():
        k, v = line.split()
        out[k] = int(v)
    return out


def parse_cpu_max(text):
    """"20000 100000" → (20000, 100000)。"max 100000" → (None, 100000)。"""
    q, p = text.split()
    return (None if q == "max" else int(q)), int(p)


def cpu_limit(text):
    """使える CPU の数（20000 100000 → 0.2）。制限なしは None。"""
    q, p = parse_cpu_max(text)
    return None if q is None else q / p


def plan(memory_mb=None, cpus=None, pids=None, period_us=PERIOD):
    """書くファイルと値。制限なしは "max"。cpu.max の割り当ては round(cpus × period)。"""
    return {"memory.max": "max" if memory_mb is None else str(memory_mb * 1024 * 1024),
            "cpu.max": f"{'max' if cpus is None else round(cpus * period_us)} {period_us}",
            "pids.max": "max" if pids is None else str(pids)}


def docker_flags(memory_mb=None, cpus=None, pids=None):
    out = []
    if memory_mb is not None:
        out.append(f"--memory={memory_mb}m")
    if cpus is not None:
        out.append(f"--cpus={cpus:g}")
    if pids is not None:
        out.append(f"--pids-limit={pids}")
    return out


def throttle(before, after):
    """cpu.stat の2回の読みの差。"""
    a, b = parse_kv(before), parse_kv(after)
    periods = b["nr_periods"] - a["nr_periods"]
    thr = b["nr_throttled"] - a["nr_throttled"]
    return {"usage_sec": (b["usage_usec"] - a["usage_usec"]) / 1e6, "periods": periods, "throttled": thr,
            "ratio": thr / periods if periods else 0.0, "throttled_sec": (b["throttled_usec"] - a["throttled_usec"]) / 1e6}


def expected_usage(cpu_max, demand_cpus, seconds):
    """使いたい CPU の数 demand_cpus で seconds 秒動いたとき、使えるはずの CPU 時間（秒）。"""
    lim = cpu_limit(cpu_max)
    return (demand_cpus if lim is None else min(demand_cpus, lim)) * seconds


def oom_killed(events_text):
    return parse_kv(events_text).get("oom_kill", 0) > 0


def workers(cpu_max, visible_cpus):
    """作業のスレッド・プロセスの数の目安。制限があれば、制限を切り上げた数（1以上、見えている数まで）。"""
    lim = cpu_limit(cpu_max)
    if lim is None:
        return visible_cpus
    return max(1, min(visible_cpus, math.ceil(lim)))
