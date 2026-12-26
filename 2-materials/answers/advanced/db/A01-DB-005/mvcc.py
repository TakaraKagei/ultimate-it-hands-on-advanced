"""版を持つデータと、スナップショットで見える範囲を決める（A01-DB-005-H1 の模範解答）。"""

from dataclasses import dataclass


class SerializationFailure(Exception):
    """ほかの人が先に更新して確定した行を、古いスナップショットのまま更新しようとした（40001 に当たる）。"""


class Busy(Exception):
    """まだ確定していないほかのトランザクションが、その行を更新している（本物なら、相手の終わりを待つ）。"""


@dataclass
class Version:
    key: str
    value: object
    xmin: int               # 作ったトランザクション
    xmax: int = 0           # 消した（新しい版を作った）トランザクション。0 なら消されていない


@dataclass(frozen=True)
class Snapshot:
    xmin: int               # これより小さい番号は、どれも終わっている
    xmax: int               # 終わったうちでいちばん大きい番号 + 1。これ以上は見えない
    xip: frozenset          # xmin 以上 xmax 未満で、まだ動いている番号


@dataclass
class Tx:
    db: "Store"
    xid: int
    level: str
    snapshot: Snapshot | None = None
    done: bool = False

    def snap(self):
        if self.level == "read committed" or self.snapshot is None:
            self.snapshot = self.db.take_snapshot()
        return self.snapshot

    def read(self, key):
        v = self.db.visible(key, self.snap(), self.xid)
        return None if v is None else v.value

    def scan(self):
        s = self.snap()
        out = {}
        for key in sorted({v.key for v in self.db.versions}):
            v = self.db.visible(key, s, self.xid)
            if v is not None:
                out[key] = v.value
        return out

    def write(self, key, value):
        self.db._write(self, key, value)

    def delete(self, key):
        self.db._write(self, key, None, delete=True)

    def commit(self):
        self.db._end(self, "committed")

    def abort(self):
        self.db._end(self, "aborted")


class Store:
    def __init__(self):
        self.versions = []
        self.status = {}        # xid → "active" / "committed" / "aborted"
        self.active = {}        # xid → Tx（動いているトランザクション）
        self.next_xid = 1

    def begin(self, level="read committed"):
        if level not in ("read committed", "repeatable read"):
            raise ValueError(level)
        tx = Tx(self, self.next_xid, level)
        self.status[tx.xid] = "active"
        self.active[tx.xid] = tx
        self.next_xid += 1
        return tx

    def take_snapshot(self):
        done = [x for x, st in self.status.items() if st != "active"]
        xmax = max(done, default=0) + 1
        active = sorted(x for x, st in self.status.items() if st == "active" and x < xmax)
        xmin = active[0] if active else xmax
        return Snapshot(xmin, xmax, frozenset(active))

    def committed_in(self, xid, snap):
        """xid の結果が、snap から見て確定しているか。"""
        if xid >= snap.xmax or xid in snap.xip:
            return False
        return self.status.get(xid) == "committed"

    def is_visible(self, v, snap, me):
        if v.xmin == me:
            created = True
        else:
            created = self.committed_in(v.xmin, snap)
        if not created:
            return False
        if v.xmax == 0:
            return True
        if v.xmax == me:
            return False
        return not self.committed_in(v.xmax, snap)

    def visible(self, key, snap, me=0):
        for v in reversed(self.versions):
            if v.key == key and self.is_visible(v, snap, me):
                return v
        return None

    def _target(self, key):
        """いま有効な版：作った人が取り消しておらず、まだ確定した人に消されていない、いちばん新しい版。"""
        for v in reversed(self.versions):
            if v.key == key and self.status.get(v.xmin) != "aborted":
                if v.xmax and self.status.get(v.xmax) == "committed":
                    return None
                return v
        return None

    def _write(self, tx, key, value, delete=False):
        if tx.done:
            raise RuntimeError("終わったトランザクション")
        snap = tx.snap()
        cur = self._target(key)
        if cur is None:
            if tx.level == "repeatable read" and self.visible(key, snap, tx.xid) is not None:
                raise SerializationFailure(key)      # 見えている行が、あとから確定した人に消された
        else:
            if cur.xmax and cur.xmax != tx.xid and self.status.get(cur.xmax) == "active":
                raise Busy(key)
            if cur.xmin != tx.xid and not self.is_visible(cur, snap, tx.xid):
                if self.status.get(cur.xmin) == "active":
                    raise Busy(key)
                if tx.level == "repeatable read":
                    raise SerializationFailure(key)
            cur.xmax = tx.xid
        if not delete:
            self.versions.append(Version(key, value, tx.xid))

    def _end(self, tx, st):
        if tx.done:
            raise RuntimeError("終わったトランザクション")
        tx.done = True
        self.status[tx.xid] = st
        del self.active[tx.xid]
