"""A01-ARCH-003-H1 模範解答：見えない時間・FIFO のグループ・DLQ を持つ、小さなキュー。"""

import itertools


class Queue:
    """clock：今の秒を返す関数。visibility：受け取ってから見えなくなる秒。
    max_receives：この回数より多く受け取られそうになったら DLQ へ移す（None なら移さない）。
    fifo：True なら、同じ group の中は送った順に 1 つずつ渡す。dedup_sec の間、同じ dedup_id は捨てる。"""

    def __init__(self, clock, visibility=30, max_receives=None, fifo=False, dedup_sec=300):
        self.clock = clock
        self.visibility = visibility
        self.max_receives = max_receives
        self.fifo = fifo
        self.dedup_sec = dedup_sec
        self.msgs = []           # 送った順
        self.dlq = []
        self.seen = {}           # dedup_id → 送った時刻
        self._ids = itertools.count(1)
        self._receipts = itertools.count(1)

    def send(self, body, group=None, dedup_id=None):
        now = self.clock()
        if self.fifo and dedup_id is not None:
            t = self.seen.get(dedup_id)
            if t is not None and now - t < self.dedup_sec:
                return None
            self.seen[dedup_id] = now
        m = {"id": next(self._ids), "body": body, "group": group, "receives": 0, "invisible_until": 0.0, "receipt": None}
        self.msgs.append(m)
        return m["id"]

    def receive(self, n=1):
        now = self.clock()
        out, busy = [], set()
        if self.fifo:
            busy = {m["group"] for m in self.msgs if m["invisible_until"] > now}
        for m in list(self.msgs):
            if len(out) >= n:
                break
            if self.fifo and m["group"] in busy:
                continue
            if m["invisible_until"] > now:
                continue
            if self.max_receives is not None and m["receives"] >= self.max_receives:
                self.msgs.remove(m)
                self.dlq.append(m)
                continue
            m["receives"] += 1
            m["invisible_until"] = now + self.visibility
            m["receipt"] = next(self._receipts)
            out.append({k: m[k] for k in ("id", "body", "group", "receives", "receipt")})
            if self.fifo:
                busy.add(m["group"])
        return out

    def delete(self, receipt):
        """最後に受け取ったときの receipt なら消して True。古い receipt なら何もしないで False。"""
        for m in self.msgs:
            if m["receipt"] == receipt:
                self.msgs.remove(m)
                return True
        return False

    def __len__(self):
        return len(self.msgs)


class Idempotent:
    """同じメッセージ（key）を 2 回処理しない。"""

    def __init__(self):
        self.done = set()

    def handle(self, key, fn):
        if key in self.done:
            return False
        fn()
        self.done.add(key)
        return True
