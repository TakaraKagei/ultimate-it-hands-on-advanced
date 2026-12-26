"""A01-OPS-005-H2 模範解答：サーキットブレーカー・待つ間隔・タイムアウトを作り、記録で確かめる。"""

import math


class Breaker:
    """closed →（続けて threshold 回失敗）→ open →（open_s 秒）→ half_open（1 件だけ通す）→ 成功で closed、失敗で open。"""

    def __init__(self, threshold=3, open_s=2.0, clock=None):
        self.threshold, self.open_s, self.clock = threshold, open_s, clock
        self.state, self.fails, self.opened_at, self.trial = "closed", 0, 0.0, False

    def allow(self):
        if self.state == "open" and self.clock() - self.opened_at >= self.open_s:
            self.state, self.trial = "half_open", False
        if self.state == "closed":
            return True
        if self.state == "half_open" and not self.trial:
            self.trial = True
            return True
        return False

    def record(self, ok):
        if ok:
            self.state, self.fails = "closed", 0
            return
        self.fails += 1
        if self.state == "half_open" or self.fails >= self.threshold:
            self.state, self.opened_at, self.fails = "open", self.clock(), 0


def backoff_ms(attempt, base_ms, cap_ms, rng):
    """待つ間隔（full jitter）：0 から min(cap, base × 2^attempt) の間で、でたらめに選ぶ。"""
    return rng.uniform(0, min(cap_ms, base_ms * 2 ** attempt))


def choose_timeout(latencies_ms, false_timeout_rate):
    """うその タイムアウト（本当は返ってくるのに切る）の割合を決め、その分位点をタイムアウトにする。"""
    s = sorted(latencies_ms)
    return s[max(0, math.ceil((1 - false_timeout_rate) * len(s)) - 1)]


def item_latencies(frontend_rows, config, before_ms=8000):
    """壊す前に、品物のサービスが ok を返した呼び出しの時間（ms）。"""
    return [t["ms"] for r in frontend_rows if r["config"] == config and r["t_ms"] < before_ms
            for t in r["tries"] if t["res"] == "ok"]


def breaker_timeline(frontend_rows, exp, target="b", config="resilient"):
    """{"first_skip": 初めて飛ばした時刻, "trials": [(時刻, 結果)]（half_open で通した 1 件）, "recovered_at": 試しが成功した時刻}"""
    rs = sorted((r for r in frontend_rows if r["config"] == config and r["exp"] == exp), key=lambda r: r["t_ms"])
    first_skip, trials = None, []
    for r in rs:
        for t in r["tries"]:
            if t["to"] != target:
                continue
            if t["res"] == "skipped" and first_skip is None:
                first_skip = r["t_ms"]
            if t.get("state") == "half_open":
                trials.append((r["t_ms"], t["res"]))
    rec = next((t for t, res in trials if res == "ok"), None)
    return {"first_skip": first_skip, "trials": trials, "recovered_at": rec}
