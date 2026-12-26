"""フロントが使うサーキットブレーカー（12-05）。

closed（通す）→ 続けて threshold 回失敗 → open（すぐ断る）→ open_s 秒たつ → half_open（1 件だけ試す）
→ 試した 1 件が成功なら closed、失敗なら open に戻る。
"""

import threading
import time


class Breaker:
    def __init__(self, threshold=3, open_s=2.0, clock=time.monotonic):
        self.threshold, self.open_s, self.clock = threshold, open_s, clock
        self.state, self.fails, self.opened_at, self.trial = "closed", 0, 0.0, False
        self.lock = threading.Lock()

    def allow(self):
        with self.lock:
            if self.state == "open" and self.clock() - self.opened_at >= self.open_s:
                self.state, self.trial = "half_open", False
            if self.state == "closed":
                return True
            if self.state == "half_open" and not self.trial:
                self.trial = True
                return True
            return False

    def record(self, ok):
        with self.lock:
            if ok:
                self.state, self.fails = "closed", 0
                return
            self.fails += 1
            if self.state == "half_open" or self.fails >= self.threshold:
                self.state, self.opened_at, self.fails = "open", self.clock(), 0
