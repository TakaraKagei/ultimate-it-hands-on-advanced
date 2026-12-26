"""同じ問い合わせを2回払わない・たくさんを早く回す（A01-AIML-011-H2 の模範解答）。"""

import hashlib
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


class Cache:
    """問い合わせ（JSON にできる辞書）→ 答え（文字列）を、ファイルにためておく。"""

    def __init__(self, path):
        self.path = Path(path)
        self.data = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
        self.hits = self.misses = 0
        self.lock = threading.Lock()

    @staticmethod
    def key(request):
        """キーの順番が違っても、同じ中身なら同じキーになるようにする。"""
        text = json.dumps(request, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def get(self, request):
        with self.lock:
            return self.data.get(self.key(request))

    def put(self, request, value):
        with self.lock:
            self.data[self.key(request)] = value

    def save(self):
        with self.lock:
            self.path.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")


def cached(fn, cache):
    """fn(request) を、cache にあればそれを返し、なければ呼んでためる関数にして返す。"""
    def wrapper(request):
        value = cache.get(request)
        if value is not None:
            with cache.lock:
                cache.hits += 1
            return value
        value = fn(request)
        cache.put(request, value)
        with cache.lock:
            cache.misses += 1
        return value
    return wrapper


def run_many(fn, requests, workers=8):
    """requests を workers 個ずつ同時に fn に渡し、元の順番のまま結果のリストを返す。"""
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(fn, requests))
