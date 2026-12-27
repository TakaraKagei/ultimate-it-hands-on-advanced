"""A01-ARCH-007-H1 模範解答：トークンバケットと固定ウィンドウ。時刻は秒（float）。"""


class TokenBucket:
    """1 秒に rate 個たまり、burst 個まで持てるバケツ。1 回の頼みで cost 個使う。"""

    def __init__(self, rate, burst, now=0.0):
        self.rate, self.burst = rate, burst
        self.tokens = float(burst)
        self.t = now

    def _refill(self, now):
        if now > self.t:
            self.tokens = min(self.burst, self.tokens + (now - self.t) * self.rate)
            self.t = now

    def allow(self, now, cost=1):
        self._refill(now)
        if self.tokens >= cost:
            self.tokens -= cost
            return True
        return False

    def retry_after(self, now, cost=1):
        """あと何秒待てば通るか。今通るなら 0。"""
        self._refill(now)
        if self.tokens >= cost:
            return 0.0
        return (cost - self.tokens) / self.rate


class FixedWindow:
    """window 秒ごとに区切り、区切りの中で limit 回まで通す。"""

    def __init__(self, limit, window):
        self.limit, self.window = limit, window
        self.w, self.count = None, 0

    def allow(self, now):
        w = int(now // self.window)
        if w != self.w:
            self.w, self.count = w, 0
        if self.count < self.limit:
            self.count += 1
            return True
        return False


def max_in_any(times, span):
    """並んだ時刻のうち、長さ span 秒のどの区間にも入りうる、いちばん多い数。"""
    times = sorted(times)
    best, j = 0, 0
    for i, t in enumerate(times):
        while times[j] <= t - span:
            j += 1
        best = max(best, i - j + 1)
    return best
