"""A01-DB-005-H2 のチェック内容。"""

from helpers import load


def setup(n=5):
    m = load("mvcc")
    db = m.Store()
    t = db.begin()
    t.write("a", 0)
    t.commit()
    return m, db


def bump(db, k=5, key="a"):
    for _ in range(k):
        w = db.begin()
        w.write(key, (w.read(key) or 0) + 1)
        w.commit()


def test_1_数える():
    v = load("vacuum")
    m, db = setup()
    bump(db, 4)
    assert v.stats(db) == {"versions": 5, "live": 1, "dead": 4}


def test_2_消す():
    v = load("vacuum")
    m, db = setup()
    bump(db, 4)
    assert v.vacuum(db) == {"removed": 4, "kept_dead": 0, "live": 1}
    assert len(db.versions) == 1 and db.begin().read("a") == 4


def test_3_長いトランザクションがあると消せない():
    v = load("vacuum")
    m, db = setup()
    r = db.begin("repeatable read")
    assert r.read("a") == 0
    bump(db, 5)
    assert v.horizon(db) == 2
    assert v.vacuum(db) == {"removed": 0, "kept_dead": 5, "live": 1}, "r より後に消された版は、r が終わるまで残す"
    assert r.read("a") == 0
    r.commit()
    assert v.vacuum(db)["removed"] == 5


def test_4_まだ読んでいないトランザクションと境目():
    v = load("vacuum")
    m, db = setup()
    idle = db.begin()            # 2：何も読んでいない（idle in transaction）
    bump(db, 3)                  # 3, 4, 5
    assert v.horizon(db) == 2, "動いているトランザクションの番号も境目になる"
    assert v.vacuum(db)["removed"] == 0
    idle.abort()
    assert v.horizon(db) == db.next_xid
    assert v.vacuum(db)["removed"] == 3
    rc = db.begin()              # read committed：いまのスナップショットの xmin が境目
    rc.read("a")
    bump(db, 2)
    assert v.horizon(db) == rc.xid
    rc.commit()


def test_5_取り消しの版と削除():
    v = load("vacuum")
    m, db = setup()
    t = db.begin()
    t.write("a", 99)
    t.write("z", 1)
    t.abort()
    assert v.vacuum(db) == {"removed": 2, "kept_dead": 0, "live": 1}, "取り消した人が作った版は、すぐ消せる"
    d = db.begin()
    d.delete("a")
    d.commit()
    assert v.vacuum(db) == {"removed": 1, "kept_dead": 0, "live": 0}
    assert db.versions == []
