"""決済のサービスの代わり（外のサービス）。1 回の確かめに 15 ミリ秒かかる。数を数えておく。"""

import itertools
import threading
import time


class FakePayment:
    def __init__(self, delay=0.015):
        self.delay = delay
        self.lock = threading.Lock()
        self.ids = itertools.count(1)
        self.held = {}          # 確保した id → 袋の数
        self.voided = 0

    def authorize(self, user, qty):
        time.sleep(self.delay)
        with self.lock:
            a = next(self.ids)
            self.held[a] = qty
        return a

    def void(self, auth):
        with self.lock:
            if self.held.pop(auth, None) is not None:
                self.voided += 1

    def charged(self):
        with self.lock:
            return len(self.held)
