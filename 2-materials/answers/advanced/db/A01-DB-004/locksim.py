"""行のロックと、待ちのグラフでデッドロックを見つける（A01-DB-004-H1 の模範解答）。"""

from collections import deque

COMPAT = {("S", "S")}


def compatible(a, b):
    return (a, b) in COMPAT


class LockManager:
    def __init__(self):
        self.held = {}      # 行 → {トランザクション: モード}
        self.queue = {}     # 行 → deque[(トランザクション, モード)]

    def holders(self, row):
        return dict(self.held.get(row, {}))

    def _can_grant(self, tx, row, mode, ignore_queue=False):
        held = self.held.get(row, {})
        others = {t: m for t, m in held.items() if t != tx}
        if any(not compatible(mode, m) for m in others.values()):
            return False
        return ignore_queue or not self.queue.get(row)

    def acquire(self, tx, row, mode):
        """'granted'・'wait'・'deadlock' のどれかを返す。"""
        if mode not in ("S", "X"):
            raise ValueError(mode)
        mine = self.held.get(row, {}).get(tx)
        if mine == "X" or mine == mode:
            return "granted"
        upgrade = mine == "S" and mode == "X"
        if self._can_grant(tx, row, mode, ignore_queue=upgrade):
            self.held.setdefault(row, {})[tx] = mode
            return "granted"
        q = self.queue.setdefault(row, deque())
        if upgrade:
            q.appendleft((tx, mode))
        else:
            q.append((tx, mode))
        if self._cycle_from(tx):
            q.remove((tx, mode))
            if not q:
                del self.queue[row]
            return "deadlock"
        return "wait"

    def waits_for(self):
        """待っているトランザクション → 待たせている相手の集合。"""
        g = {}
        for row, q in self.queue.items():
            held = self.held.get(row, {})
            for i, (tx, mode) in enumerate(q):
                block = {t for t, m in held.items() if t != tx and not compatible(mode, m)}
                block |= {t for t, m in list(q)[:i] if t != tx and not (compatible(mode, m))}
                if block:
                    g.setdefault(tx, set()).update(block)
        return g

    def _cycle_from(self, start):
        g = self.waits_for()
        seen, todo = set(), deque(g.get(start, ()))
        while todo:
            t = todo.popleft()
            if t == start:
                return True
            if t not in seen:
                seen.add(t)
                todo.extend(g.get(t, ()))
        return False

    def release_all(self, tx):
        """tx のロックを全部はずし、待ちの列からも消す。新しくロックを得た (トランザクション, 行) を順に返す。"""
        rows = [r for r, h in self.held.items() if tx in h]
        for r in rows:
            del self.held[r][tx]
            if not self.held[r]:
                del self.held[r]
        for r, q in list(self.queue.items()):
            self.queue[r] = deque((t, m) for t, m in q if t != tx)
        granted = []
        for r in sorted(self.queue, key=str):
            q = self.queue[r]
            while q:
                t, m = q[0]
                if not self._can_grant(t, r, m, ignore_queue=True):
                    break
                q.popleft()
                self.held.setdefault(r, {})[t] = m
                granted.append((t, r))
            if not q:
                del self.queue[r]
        return granted
