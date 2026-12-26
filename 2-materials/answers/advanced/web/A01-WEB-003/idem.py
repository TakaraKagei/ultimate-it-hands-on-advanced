"""冪等キーとエラーの形（A01-WEB-003-H2 の模範解答）。"""

import hashlib
import json
import threading
import time


def problem(status, title, detail=None, type="about:blank", instance=None, **ext):
    """RFC 9457 の Problem Details の辞書。None のものは入れない。"""
    d = {"type": type, "title": title, "status": status}
    if detail is not None:
        d["detail"] = detail
    if instance is not None:
        d["instance"] = instance
    d.update(ext)
    return d


def fingerprint(method, path, body):
    """リクエストの指紋。JSON なら、キーの順や空白の違いを無視する。"""
    try:
        canon = json.dumps(json.loads(body), sort_keys=True, separators=(",", ":")).encode()
    except (ValueError, UnicodeDecodeError):
        canon = body
    return hashlib.sha256(method.upper().encode() + b" " + path.encode() + b"\n" + canon).hexdigest()


class IdempotencyStore:
    def __init__(self, ttl=86400, clock=time.time):
        self.ttl = ttl
        self.clock = clock
        self.lock = threading.Lock()
        self.items = {}     # key -> {"fp", "state": "running"|"done", "response", "t"}

    def begin(self, key, fp):
        """("new", None)・("replay", 返事)・("conflict", problem)・("mismatch", problem) のどれか。"""
        with self.lock:
            now = self.clock()
            e = self.items.get(key)
            if e is not None and now - e["t"] >= self.ttl:
                del self.items[key]
                e = None
            if e is None:
                self.items[key] = {"fp": fp, "state": "running", "response": None, "t": now}
                return "new", None
            if e["fp"] != fp:
                return "mismatch", problem(422, "Unprocessable Content",
                                           "同じ冪等キーが、違う中身のリクエストに使われました")
            if e["state"] == "running":
                return "conflict", problem(409, "Conflict", "同じ冪等キーのリクエストを、まだ処理しています")
            return "replay", e["response"]

    def finish(self, key, response):
        with self.lock:
            e = self.items[key]
            e["state"], e["response"] = "done", response

    def fail(self, key):
        """何もせずに失敗したとき、キーを消して、やり直せるようにする。"""
        with self.lock:
            self.items.pop(key, None)

    def purge(self):
        with self.lock:
            now = self.clock()
            old = [k for k, e in self.items.items() if now - e["t"] >= self.ttl]
            for k in old:
                del self.items[k]
            return len(old)


def handle(store, key, method, path, body, do):
    """冪等キーつきで do() を1回だけ動かす。返すのは (状態コード, 辞書, 再送か)。
    do() は (状態コード, 辞書) を返す。例外なら fail して 500 の problem。"""
    if not key:
        return 400, problem(400, "Bad Request", "Idempotency-Key ヘッダーが必要です"), False
    kind, resp = store.begin(key, fingerprint(method, path, body))
    if kind == "replay":
        return resp[0], resp[1], True
    if kind in ("conflict", "mismatch"):
        return resp["status"], resp, False
    try:
        result = do()
    except Exception:  # noqa: BLE001
        store.fail(key)
        return 500, problem(500, "Internal Server Error"), False
    store.finish(key, result)
    return result[0], result[1], False
