"""A01-CAP-004-H1 模範解答：外のサービスが遅れたり落ちたりしたときの、送り直しとサーキットブレーカー。"""

import random
import time


class CircuitOpen(Exception):
    """ブレーカーが開いていて、呼ばずに失敗した。"""


def backoff(attempt, base=0.1, cap=2.0, rng=random.random):
    """attempt 回目（0 から）の送り直しの前に待つ秒。full jitter：0 〜 min(cap, base × 2^attempt) の一様乱数。"""
    return rng() * min(cap, base * (2 ** attempt))


def retry(fn, attempts=3, base=0.1, cap=2.0, sleep=time.sleep, rng=random.random,
          retry_on=(TimeoutError, ConnectionError)):
    """fn() を最大 attempts 回呼ぶ。retry_on の例外だけ送り直す。ほかの例外はすぐ投げる。"""
    for i in range(attempts):
        try:
            return fn()
        except retry_on:
            if i == attempts - 1:
                raise
            sleep(backoff(i, base, cap, rng))


class CircuitBreaker:
    """続けて threshold 回失敗したら開く。cooldown 秒たったら半開きにして、1 件だけ試す。"""

    def __init__(self, threshold=5, cooldown=1.0, clock=time.monotonic):
        self.threshold, self.cooldown, self.clock = threshold, cooldown, clock
        self.failures = 0
        self.opened_at = None
        self.trial = False

    @property
    def state(self):
        if self.opened_at is None:
            return "closed"
        if self.trial or self.clock() - self.opened_at >= self.cooldown:
            return "half_open"
        return "open"

    def allow(self):
        s = self.state
        if s == "closed":
            return True
        if s == "half_open" and not self.trial:
            self.trial = True
            return True
        return False

    def success(self):
        self.failures, self.opened_at, self.trial = 0, None, False

    def failure(self):
        if self.trial or self.opened_at is not None:
            self.opened_at, self.trial = self.clock(), False
            return
        self.failures += 1
        if self.failures >= self.threshold:
            self.opened_at = self.clock()

    def call(self, fn):
        if not self.allow():
            raise CircuitOpen("相手が落ちているようなので、呼ばずに失敗します")
        try:
            r = fn()
        except Exception:
            self.failure()
            raise
        self.success()
        return r
