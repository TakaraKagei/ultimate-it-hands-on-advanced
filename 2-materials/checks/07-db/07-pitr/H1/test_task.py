"""A01-DB-007-H1 のチェック内容。fixtures/waldump.txt は、実験室で事故を起こしたときの WAL（Heap と Transaction の行）。"""

import json

from helpers import TARGET, load

SAMPLE = """\
rmgr: Heap        len (rec/tot):     79/    79, tx:        873, lsn: 0/07007BE8, prev 0/07007B80, desc: INSERT off: 130, flags: 0x00, blkref #0: rel 1663/16384/16412 blk 3
rmgr: Heap        len (rec/tot):     59/  7999, tx:        874, lsn: 0/07008F10, prev 0/07007C38, desc: INSERT+INIT off: 1, flags: 0x00, blkref #0: rel 1663/16384/16412 blk 4 FPW
rmgr: Transaction len (rec/tot):     34/    34, tx:        873, lsn: 0/070099C0, prev 0/07009980, desc: COMMIT 2026-12-25 18:08:15.323547 UTC
rmgr: Heap        len (rec/tot):     54/    54, tx:        875, lsn: 0/0700A000, prev 0/070099C0, desc: DELETE xmax: 875, off: 1, infobits: [KEYS_UPDATED], flags: 0x00
rmgr: Heap        len (rec/tot):     72/    72, tx:        875, lsn: 0/0700A040, prev 0/0700A000, desc: HOT_UPDATE old_xmax: 875, old_off: 2
rmgr: Transaction len (rec/tot):     34/    34, tx:        875, lsn: 0/0700A100, prev 0/0700A040, desc: ABORT 2026-12-25 18:08:16 UTC
rmgr: Standby     len (rec/tot):     50/    50, tx:          0, lsn: 0/0700A140, prev 0/0700A100, desc: RUNNING_XACTS nextXid 876
ここは読めない行
"""


def real():
    w = load("waldump")
    lines = (TARGET / "fixtures" / "waldump.txt").read_text().splitlines()
    acc = json.loads((TARGET / "fixtures" / "accident.json").read_text())
    return w, w.transactions(w.parse(lines)), acc


def test_1_番号():
    w = load("waldump")
    assert w.lsn("0/07022DC0") == 0x07022DC0
    assert w.lsn("1/0") == 1 << 32
    assert w.fmt_lsn(0x07022DC0) == "0/7022DC0"
    assert w.fmt_lsn((2 << 32) + 0xAB) == "2/AB"


def test_2_読む():
    w = load("waldump")
    recs = w.parse(SAMPLE.splitlines())
    assert len(recs) == 7, "形の合う行だけを読む"
    r = recs[0]
    assert (r.rmgr, r.xid, r.lsn, r.kind, r.time) == ("Heap", 873, 0x07007BE8, "INSERT", None)
    assert recs[2].kind == "COMMIT" and recs[2].time == "2026-12-25 18:08:15.323547 UTC"
    assert recs[5].time == "2026-12-25 18:08:16 UTC"
    assert recs[6].rmgr == "Standby" and recs[6].xid == 0


def test_3_トランザクションにまとめる():
    w = load("waldump")
    txs = w.transactions(w.parse(SAMPLE.splitlines()))
    assert sorted(txs) == [873, 874, 875], "tx: 0 は入れない"
    a, b, c = txs[873], txs[874], txs[875]
    assert (a.inserts, a.status, a.first_lsn, a.end_lsn) == (1, "committed", 0x07007BE8, 0x070099C0)
    assert (b.inserts, b.status, b.end_lsn) == (1, None, None), "INSERT+INIT も1件。終わりが見えなければ None"
    assert (c.deletes, c.updates, c.status, c.time) == (1, 1, "aborted", "2026-12-25 18:08:16 UTC"), "HOT_UPDATE は更新"


def test_4_事故を見つける():
    w, txs, acc = real()
    s = w.suspects(txs)
    assert len(s) == 1, [t.xid for t in s]
    tx = s[0]
    assert tx.xid == int(acc["accident_xid"]) and tx.deletes == acc["rows_just_before_accident"]
    assert w.recovery_settings(tx) == {"recovery_target_xid": acc["accident_xid"], "recovery_target_inclusive": "false"}
    assert w.suspects(txs, min_rows=100_000) == []
    assert tx.time.startswith(acc["accident_time"][:10])


def test_5_あとから入った注文():
    w, txs, acc = real()
    tx = w.suspects(txs)[0]
    after = w.committed_after(txs, tx)
    assert sum(t.inserts for t in after) == acc["rows_after_accident"], "事故のあとに確定した注文は、戻したあと入れ直す"
    assert all(t.end_lsn > tx.end_lsn for t in after)
    assert [t.end_lsn for t in after] == sorted(t.end_lsn for t in after)
