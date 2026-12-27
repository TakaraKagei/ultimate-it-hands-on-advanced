"""A01-ARCH-002-H1 模範解答：期限つきのキャッシュと、同じ読み込みを 1 回にまとめる仕組み。"""

import random
import threading
import time


class TTLCache:
    """値に「新しいうちの期限」を付けて持つ。期限を過ぎても、stale_sec の間は古い値として残す。"""

    def __init__(self, clock=time.monotonic, stale_sec=0.0):
        self.clock = clock
        self.stale_sec = stale_sec
        self.items = {}
        self.lock = threading.Lock()

    def set(self, key, value, ttl):
        with self.lock:
            self.items[key] = (value, self.clock() + ttl)

    def get(self, key):
        """新しい値だけ返す。なければ None。"""
        r = self.get_stale(key)
        return r[0] if r and r[1] else None

    def get_stale(self, key):
        """(値, 新しいか) を返す。古い値を残す期間も過ぎていれば消して None。"""
        with self.lock:
            item = self.items.get(key)
            if item is None:
                return None
            value, until = item
            now = self.clock()
            if now < until:
                return value, True
            if now < until + self.stale_sec:
                return value, False
            del self.items[key]
            return None

    def delete(self, key):
        with self.lock:
            self.items.pop(key, None)


class SingleFlight:
    """同じキーの読み込みが同時に来たら、1 回だけ実行して結果を全員に配る。"""

    def __init__(self):
        self.lock = threading.Lock()
        self.calls = {}
        self.runs = 0

    def do(self, key, fn):
        with self.lock:
            call = self.calls.get(key)
            if call is None:
                call = {"done": threading.Event(), "value": None, "error": None}
                self.calls[key] = call
                leader = True
                self.runs += 1
            else:
                leader = False
        if leader:
            try:
                call["value"] = fn()
            except Exception as e:  # noqa: BLE001
                call["error"] = e
            finally:
                with self.lock:
                    del self.calls[key]
                call["done"].set()
        else:
            call["done"].wait()
        if call["error"] is not None:
            raise call["error"]
        return call["value"]


def jittered_ttl(base, jitter, rnd=random):
    """期限を ±jitter の割合でずらす。同じ時刻に入れた値が、同じ時刻に切れないように。"""
    return base * (1 + rnd.uniform(-jitter, jitter))


def read_through(cache, key, load, ttl, sf=None, stale_ok=False):
    """新しい値があれば返す。古い値があって stale_ok なら、それを返して裏で 1 回だけ読み直す。
    なければ読み込む（sf があれば同時の読み込みを 1 回にまとめる）。"""
    r = cache.get_stale(key)
    if r and r[1]:
        return r[0]

    def refill():
        v = load(key)
        cache.set(key, v, ttl)
        return v

    if r and stale_ok:
        def bg():
            try:
                (sf.do(key, refill) if sf else refill())
            except Exception:  # noqa: BLE001
                pass   # 読み直しに失敗しても、古い値で答え続ける
        threading.Thread(target=bg, daemon=True).start()
        return r[0]
    return sf.do(key, refill) if sf else refill()
