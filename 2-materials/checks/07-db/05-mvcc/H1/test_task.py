"""A01-DB-005-H1 のチェック内容。"""

from helpers import load


def fresh():
    m = load("mvcc")
    db = m.Store()
    t = db.begin()
    t.write("a", 1000)
    t.commit()
    return m, db


def test_1_版と番号():
    m, db = fresh()
    assert len(db.versions) == 1
    v = db.versions[0]
    assert (v.key, v.value, v.xmin, v.xmax) == ("a", 1000, 1, 0), "最初のトランザクションの番号は 1。xmax は 0"
    t = db.begin()
    assert t.xid == 2
    t.write("a", 1200)
    assert [(x.value, x.xmin, x.xmax) for x in db.versions] == [(1000, 1, 2), (1200, 2, 0)], \
        "更新は、古い版の xmax に自分の番号を入れ、新しい版を足す（上書きしない）"
    try:
        db.begin("serializable")
        raise AssertionError("read committed と repeatable read 以外は ValueError")
    except ValueError:
        pass


def test_2_スナップショット():
    m, db = fresh()
    b = db.begin()          # 2：動いたまま
    c = db.begin()          # 3
    c.write("x", 1)
    c.commit()
    s = db.take_snapshot()
    assert (s.xmin, s.xmax, set(s.xip)) == (2, 4, {2}), s
    d = db.begin()          # 4：まだ何もしていない
    s2 = db.take_snapshot()
    assert s2.xmax == 4 and 4 not in s2.xip, "xmax は、終わったいちばん大きい番号 + 1。それ以上の番号は xip に入れない"
    b.abort()
    d.abort()
    s3 = db.take_snapshot()
    assert (s3.xmin, s3.xmax, set(s3.xip)) == (5, 5, set()), "動いているものがなければ xmin = xmax"


def test_3_読む人は書く人を待たない():
    m, db = fresh()
    r = db.begin("repeatable read")
    assert r.read("a") == 1000
    w = db.begin()
    w.write("a", 1200)
    assert w.read("a") == 1200, "自分の書いた版は見える"
    assert r.read("a") == 1000, "確定していない版は見えない"
    w.commit()
    assert r.read("a") == 1000, "repeatable read は最初のスナップショットのまま"
    rc = db.begin()
    assert rc.read("a") == 1200
    w2 = db.begin()
    w2.write("a", 1300)
    w2.commit()
    assert rc.read("a") == 1300, "read committed は文ごとに新しいスナップショット"
    assert r.scan() == {"a": 1000}
    n = db.begin()
    n.write("b", 1)
    n.commit()
    assert r.scan() == {"a": 1000} and rc.scan() == {"a": 1300, "b": 1}


def test_4_書く人どうし():
    m, db = fresh()
    w = db.begin()
    w.write("a", 1200)
    x = db.begin()
    try:
        x.write("a", 900)
        raise AssertionError("確定していない人が更新中の行は Busy")
    except m.Busy:
        pass
    r = db.begin("repeatable read")
    assert r.read("a") == 1000
    w.commit()
    try:
        r.write("a", 900)
        raise AssertionError("repeatable read で、スナップショットのあとに確定した更新がある行は SerializationFailure")
    except m.SerializationFailure:
        pass
    assert x.read("a") == 1200
    x.write("a", x.read("a") - 100)
    x.commit()
    assert db.begin().read("a") == 1100
    r2 = db.begin("repeatable read")
    r2.read("a")
    d = db.begin()
    d.delete("a")
    d.commit()
    try:
        r2.delete("a")
        raise AssertionError("見えている行を、あとから確定した人が消していても SerializationFailure")
    except m.SerializationFailure:
        pass


def test_5_取り消しと削除():
    m, db = fresh()
    t = db.begin()
    t.write("a", 5)
    t.write("b", 7)
    t.abort()
    assert db.begin().scan() == {"a": 1000}, "取り消した人の版は見えず、消したことにもならない"
    u = db.begin()
    u.write("a", 2000)
    u.commit()
    assert db.begin().read("a") == 2000, "取り消した人が xmax を付けた版も、あとから更新できる"
    d = db.begin()
    d.delete("a")
    assert d.read("a") is None
    assert db.begin().read("a") == 2000
    d.commit()
    assert db.begin().read("a") is None
    assert db.begin().scan() == {}
