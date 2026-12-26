"""A01-DB-009-H2 の模範解答：LSM 木のキー・バリュー・ストア。

フォルダの中身
  wal.log            まだ SSTable に書き出していない変更（wal.py の形）
  sst-000001.sst …   書き出した表（キーの順。消した印も入る）
  MANIFEST           使っている SSTable の名前を、古い順に1行ずつ
SSTable の形：wal.py の記録をキーの順に並べ、そのあとに JSON の目次（16 件ごとのキーと位置・ブルームフィルタ・件数）、
最後に目次の長さ 8 バイト。
"""

import hashlib
import heapq
import json
import os
from pathlib import Path

import wal as W

TOMB = None


class Bloom:
    """m ビット・k 個のハッシュのブルームフィルタ。位置は blake2b の 2 つの値で h1 + i*h2 を m で割った余り。"""

    def __init__(self, m, k, bits=None):
        self.m, self.k = m, k
        self.bits = bytearray(bits) if bits is not None else bytearray((m + 7) // 8)

    def _pos(self, key):
        h = hashlib.blake2b(key, digest_size=16).digest()
        h1, h2 = int.from_bytes(h[:8], "little"), int.from_bytes(h[8:], "little") | 1
        return [(h1 + i * h2) % self.m for i in range(self.k)]

    def add(self, key):
        for p in self._pos(key):
            self.bits[p // 8] |= 1 << (p % 8)

    def might_contain(self, key):
        return all(self.bits[p // 8] >> (p % 8) & 1 for p in self._pos(key))


def _fsync_dir(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


class SSTable:
    EVERY = 16

    def __init__(self, path):
        self.path = Path(path)
        data = self.path.read_bytes()
        n = int.from_bytes(data[-8:], "little")
        meta = json.loads(data[-8 - n:-8])
        self.index = [(bytes.fromhex(k), off) for k, off in meta["index"]]
        self.data_end = meta["data_end"]
        self.count = meta["count"]
        self.bloom = Bloom(meta["m"], meta["k"], bytes.fromhex(meta["bloom"]))

    @staticmethod
    def write(path, items, bits_per_key=10):
        """items はキーの順の (key, value or None)。一時ファイルに書いて fsync し、名前を変える。書いたバイト数を返す。"""
        items = list(items)
        m = max(64, bits_per_key * len(items))
        bloom = Bloom(m, max(1, round(bits_per_key * 0.69)))
        buf, index = bytearray(), []
        for i, (k, v) in enumerate(items):
            if i % SSTable.EVERY == 0:
                index.append([k.hex(), len(buf)])
            bloom.add(k)
            buf += W.encode(W.DEL, k) if v is TOMB else W.encode(W.PUT, k, v)
        meta = json.dumps({"index": index, "data_end": len(buf), "count": len(items), "m": bloom.m, "k": bloom.k,
                           "bloom": bloom.bits.hex()}).encode()
        buf += meta + len(meta).to_bytes(8, "little")
        tmp = Path(str(path) + ".tmp")
        with open(tmp, "wb") as f:
            f.write(buf)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
        return len(buf)

    def _block(self, i):
        start = self.index[i][1]
        end = self.index[i + 1][1] if i + 1 < len(self.index) else self.data_end
        with open(self.path, "rb") as f:
            f.seek(start)
            recs, _ = W.decode(f.read(end - start))
        return recs

    def get(self, key):
        """(見つかったか, 値 or None)。"""
        lo, hi = 0, len(self.index)
        while lo < hi:
            mid = (lo + hi) // 2
            if self.index[mid][0] <= key:
                lo = mid + 1
            else:
                hi = mid
        if lo == 0:
            return False, None
        for op, k, v in self._block(lo - 1):
            if k == key:
                return True, (v if op == W.PUT else TOMB)
        return False, None

    def items(self):
        with open(self.path, "rb") as f:
            recs, _ = W.decode(f.read(self.data_end))
        for op, k, v in recs:
            yield k, (v if op == W.PUT else TOMB)


class LSM:
    def __init__(self, path, memtable_limit=1000, sync="always", bits_per_key=10):
        self.dir = Path(path)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.limit, self.bits = memtable_limit, bits_per_key
        self.reads = 0
        self.bytes_written = 0
        man = self.dir / "MANIFEST"
        names = man.read_text().split() if man.exists() else []
        self.tables = [SSTable(self.dir / n) for n in names]
        for p in self.dir.glob("sst-*.sst*"):
            if p.name not in names:
                p.unlink()
        self.next = max([int(n[4:10]) for n in names] + [0]) + 1
        self.wal = W.WAL(self.dir / "wal.log", sync=sync)
        self.mem = {}
        for op, k, v in self.wal.recovered:
            self.mem[k] = v if op == W.PUT else TOMB

    @property
    def sstables(self):
        return len(self.tables)

    def put(self, key, value):
        self.bytes_written += self.wal.append(W.PUT, key, value)
        self.mem[key] = value
        self._maybe_flush()

    def delete(self, key):
        self.bytes_written += self.wal.append(W.DEL, key)
        self.mem[key] = TOMB
        self._maybe_flush()

    def _maybe_flush(self):
        if len(self.mem) >= self.limit:
            self.flush()

    def get(self, key):
        if key in self.mem:
            return self.mem[key]
        for t in reversed(self.tables):
            if not t.bloom.might_contain(key):
                continue
            self.reads += 1
            found, v = t.get(key)
            if found:
                return v
        return None

    def _manifest(self, names):
        tmp = self.dir / "MANIFEST.tmp"
        tmp.write_text("".join(n + "\n" for n in names))
        with open(tmp, "rb+") as f:
            os.fsync(f.fileno())
        os.replace(tmp, self.dir / "MANIFEST")
        _fsync_dir(self.dir)

    def _new_name(self):
        name = f"sst-{self.next:06d}.sst"
        self.next += 1
        return name

    def flush(self):
        """メモリの表を SSTable に書き出し、MANIFEST を書きかえてから、WAL を空にする。"""
        if not self.mem:
            return
        name = self._new_name()
        self.bytes_written += SSTable.write(self.dir / name, sorted(self.mem.items()), self.bits)
        self._manifest([t.path.name for t in self.tables] + [name])
        self.tables.append(SSTable(self.dir / name))
        self.wal.reset()
        self.mem = {}

    def _merged(self, sources):
        """sources は新しい順の (key, value) のキー順の列。同じキーは新しいほうだけ。"""
        def tagged(age, src):          # age を引数で受け取る（ジェネレーターの中で外の変数を使うと、最後の値になる）
            for k, v in src:
                yield k, age, v

        heap = heapq.merge(*[tagged(age, src) for age, src in enumerate(sources)], key=lambda x: (x[0], x[1]))
        last = object()
        for k, _, v in heap:
            if k != last:
                last = k
                yield k, v

    def compact(self):
        """すべての SSTable を1つにまとめる。古い値と消した印は捨てる。"""
        if len(self.tables) <= 1 and not any(v is TOMB for t in self.tables for _, v in t.items()):
            return
        items = [(k, v) for k, v in self._merged([t.items() for t in reversed(self.tables)]) if v is not TOMB]
        old = self.tables
        name = self._new_name()
        self.bytes_written += SSTable.write(self.dir / name, items, self.bits)
        self._manifest([name])
        self.tables = [SSTable(self.dir / name)]
        for t in old:
            t.path.unlink()

    def scan(self, lo=None, hi=None):
        """lo <= key < hi の (key, value) をキーの順に（消したものは除く）。"""
        mem = sorted(self.mem.items())
        out = []
        for k, v in self._merged([iter(mem)] + [t.items() for t in reversed(self.tables)]):
            if (lo is None or k >= lo) and (hi is None or k < hi) and v is not TOMB:
                out.append((k, v))
        return out

    def close(self):
        self.wal.close()
