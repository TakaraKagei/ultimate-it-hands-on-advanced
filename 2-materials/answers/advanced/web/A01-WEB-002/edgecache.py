"""CDN の入口（エッジ）のキャッシュ（A01-WEB-002-H2 の模範解答）。"""

import threading
import time

import cachepolicy as P


class Edge:
    def __init__(self, fetch, clock=time.time, shared=True):
        """fetch(path, headers) -> (status, headers, body)。"""
        self.fetch = fetch
        self.clock = clock
        self.shared = shared
        self.store = {}      # path -> [ {"vkey", "status", "headers", "body", "req_t", "resp_t"} ]
        self.lock = threading.Lock()
        self.pending = set()
        self.stats = {"HIT": 0, "MISS": 0, "REVALIDATED": 0, "EXPIRED": 0, "STALE": 0, "BYPASS": 0,
                      "origin_requests": 0, "origin_bytes": 0}

    def _origin(self, path, headers):
        t0 = self.clock()
        status, rh, body = self.fetch(path, headers)
        with self.lock:
            self.stats["origin_requests"] += 1
            self.stats["origin_bytes"] += len(body)
        return t0, self.clock(), status, dict(rh), body

    def _find(self, path, req_headers):
        for e in self.store.get(path, []):
            if e["vkey"] is not None and e["vkey"] == P.vary_key(req_headers, e["headers"]):
                return e
        return None

    def _save(self, path, req_headers, t0, t1, status, rh, body):
        vk = P.vary_key(req_headers, rh)
        entry = {"vkey": vk, "status": status, "headers": rh, "body": body, "req_t": t0, "resp_t": t1}
        lst = [e for e in self.store.get(path, []) if e["vkey"] != vk]
        self.store[path] = lst + [entry]
        return entry

    def _reply(self, e, outcome, now):
        hd = dict(e["headers"])
        hd["Age"] = str(int(P.current_age(e["headers"], e["req_t"], e["resp_t"], now)))
        hd["X-Cache"] = outcome
        with self.lock:
            self.stats[outcome] += 1
        return e["status"], hd, e["body"], outcome

    def get(self, path, req_headers=None):
        """(状態コード, ヘッダー, 中身, 結果) を返す。結果は HIT・MISS・REVALIDATED・EXPIRED・STALE・BYPASS。"""
        req_headers = req_headers or {}
        now = self.clock()
        with self.lock:
            e = self._find(path, req_headers)
        if e is not None:
            age = P.current_age(e["headers"], e["req_t"], e["resp_t"], now)
            life = P.freshness_lifetime(e["headers"], self.shared)
            if age < life and not P.needs_validation(e["headers"]):
                return self._reply(e, "HIT", now)
            swr = P._secs(P.parse_cc(P.h(e["headers"], "Cache-Control")).get("stale-while-revalidate"))
            if swr and age < life + swr and not P.needs_validation(e["headers"]):
                with self.lock:
                    self.pending.add((path, tuple(sorted(req_headers.items()))))
                return self._reply(e, "STALE", now)
            cond = dict(req_headers)
            cond.update(P.conditional_headers(e["headers"]))
            t0, t1, status, rh, body = self._origin(path, cond)
            if status == 304:
                merged = dict(e["headers"])
                merged.update({k: v for k, v in rh.items() if k.lower() not in ("content-length",)})
                with self.lock:
                    ne = self._save(path, req_headers, t0, t1, e["status"], merged, e["body"])
                return self._reply(ne, "REVALIDATED", self.clock())
            return self._keep(path, req_headers, t0, t1, status, rh, body, "EXPIRED")
        t0, t1, status, rh, body = self._origin(path, req_headers)
        return self._keep(path, req_headers, t0, t1, status, rh, body, "MISS")

    def _keep(self, path, req_headers, t0, t1, status, rh, body, outcome):
        if P.storable("GET", req_headers, status, rh, self.shared) and P.vary_key(req_headers, rh) is not None:
            with self.lock:
                e = self._save(path, req_headers, t0, t1, status, rh, body)
            return self._reply(e, outcome, self.clock())
        with self.lock:
            self.store.pop(path, None) if outcome == "EXPIRED" else None
        e = {"status": status, "headers": rh, "body": body, "req_t": t0, "resp_t": t1}
        return self._reply(e, "BYPASS", self.clock())

    def refresh(self):
        """STALE で返したものを、取り直す（裏で呼ぶ）。取り直した数を返す。"""
        with self.lock:
            todo, self.pending = self.pending, set()
        for path, rh in todo:
            req = dict(rh)
            with self.lock:
                e = self._find(path, req)
            cond = dict(req)
            if e:
                cond.update(P.conditional_headers(e["headers"]))
            t0, t1, status, hd, body = self._origin(path, cond)
            with self.lock:
                if status == 304 and e:
                    merged = dict(e["headers"])
                    merged.update({k: v for k, v in hd.items() if k.lower() != "content-length"})
                    self._save(path, req, t0, t1, e["status"], merged, e["body"])
                elif P.storable("GET", req, status, hd, self.shared):
                    self._save(path, req, t0, t1, status, hd, body)
        return len(todo)

    def purge(self, path):
        with self.lock:
            return self.store.pop(path, None) is not None
