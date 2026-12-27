"""練習用のデータベース。接続は 4 本だけで、1 回の問い合わせに 40 ミリ秒かかる。"""

import threading
import time


class FakeDB:
    def __init__(self, connections=4, query_sec=0.040):
        self.pool = threading.Semaphore(connections)
        self.query_sec = query_sec
        self.lock = threading.Lock()
        self.data = {}
        self.queries = 0
        self.max_waiting = 0
        self._waiting = 0

    def load(self, key):
        with self.lock:
            self._waiting += 1
            self.max_waiting = max(self.max_waiting, self._waiting)
        with self.pool:
            with self.lock:
                self._waiting -= 1
                self.queries += 1
            time.sleep(self.query_sec)
            return self.data.get(key, f"{key} の中身")
