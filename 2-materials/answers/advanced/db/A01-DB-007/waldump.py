"""pg_waldump の出力を読んで、事故のトランザクションを見つけ、どこまで戻すかを決める（A01-DB-007-H1 の模範解答）。"""

import re
from dataclasses import dataclass

LINE = re.compile(r"^rmgr: (\w+)\s+len \(rec/tot\):\s*\d+/\s*\d+, tx:\s*(\d+), lsn: ([0-9A-F]+/[0-9A-F]+), "
                  r"prev [0-9A-F]+/[0-9A-F]+, desc: (\S+)(?: (.*))?$")
TIME = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d(?:\.\d+)? \w+)")
KINDS = {"INSERT": "insert", "INSERT+INIT": "insert", "UPDATE": "update", "HOT_UPDATE": "update",
         "DELETE": "delete"}


def lsn(text):
    hi, lo = text.split("/")
    return (int(hi, 16) << 32) + int(lo, 16)


def fmt_lsn(n):
    return f"{n >> 32:X}/{n & 0xFFFFFFFF:X}"


@dataclass
class Record:
    rmgr: str
    xid: int
    lsn: int
    kind: str
    time: str | None = None


@dataclass
class Tx:
    xid: int
    inserts: int = 0
    updates: int = 0
    deletes: int = 0
    first_lsn: int | None = None
    end_lsn: int | None = None
    status: str | None = None       # "committed" / "aborted" / None（終わりが見えない）
    time: str | None = None


def parse(lines):
    out = []
    for line in lines:
        m = LINE.match(line.strip())
        if not m:
            continue
        rmgr, xid, l, kind, rest = m.groups()
        t = None
        if rmgr == "Transaction" and kind in ("COMMIT", "ABORT") and rest:
            tm = TIME.match(rest)
            t = tm.group(1) if tm else None
        out.append(Record(rmgr, int(xid), lsn(l), kind, t))
    return out


def transactions(records):
    txs = {}
    for r in records:
        if r.xid == 0:
            continue
        tx = txs.setdefault(r.xid, Tx(r.xid))
        if tx.first_lsn is None or r.lsn < tx.first_lsn:
            tx.first_lsn = r.lsn
        if r.rmgr == "Heap" and r.kind in KINDS:
            k = KINDS[r.kind]
            setattr(tx, k + "s", getattr(tx, k + "s") + 1)
        elif r.rmgr == "Transaction" and r.kind in ("COMMIT", "ABORT"):
            tx.status = "committed" if r.kind == "COMMIT" else "aborted"
            tx.end_lsn = r.lsn
            tx.time = r.time
    return txs


def suspects(txs, min_rows=100):
    """確定したトランザクションのうち、消した・変えた行が min_rows 以上のもの（LSN の順）。"""
    hit = [t for t in txs.values() if t.status == "committed" and t.deletes + t.updates >= min_rows]
    return sorted(hit, key=lambda t: t.first_lsn)


def recovery_settings(tx):
    """tx の確定の直前で止める設定。"""
    return {"recovery_target_xid": str(tx.xid), "recovery_target_inclusive": "false"}


def committed_after(txs, tx):
    """tx より後に確定したトランザクション（戻したあと、もう一度入れ直す必要がある）。"""
    return sorted((t for t in txs.values() if t.status == "committed" and t.end_lsn > tx.end_lsn),
                  key=lambda t: t.end_lsn)
