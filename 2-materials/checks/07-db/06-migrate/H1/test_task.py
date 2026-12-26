"""A01-DB-006-H1 のチェック内容。fixtures/ddl.json は、PostgreSQL 18 で測ったロックと書き直し。"""

import json

from helpers import TARGET, load

TYPES = {"code": "varchar(20)", "status": "text", "member_id": "integer", "total": "integer"}


def measured():
    d = json.loads((TARGET / "fixtures" / "ddl.json").read_text(encoding="utf-8"))
    return [e for e in d["ddl"] if "error" not in e], d["set_not_null_with_check"]


def codes(found):
    return sorted((f.index, f.code) for f in found)


def test_1_測った結果と同じロックと書き直し():
    m = load("lint")
    rows, _ = measured()
    for e in rows:
        info = m.classify(e["sql"], m.Context(types=dict(TYPES)))
        assert (info.lock, info.rewrite) == (e["lock"], e["rewrite"]), \
            f"{e['sql']}\n  あなた：{info.lock} 書き直し={info.rewrite}\n  測定：{e['lock']} 書き直し={e['rewrite']}"


def test_2_全部を読むか():
    m = load("lint")
    c = m.classify
    assert c("alter table t alter column x set not null").scan
    assert c("alter table t add constraint k check (x > 0)").scan
    assert not c("alter table t add constraint k check (x > 0) not valid").scan
    assert c("alter table t validate constraint k").scan
    assert not c("alter table t add constraint f foreign key (a) references s not valid").scan
    assert c("create index i on t (x)").scan and c("create index concurrently i on t (x)").scan
    assert c("update t set x = 1").scan and not c("update t set x = 1 where id < 100").scan
    assert not c("alter table t add column y int").scan
    ctx = m.Context(not_null_checked={"x"})
    assert not c("alter table t alter column x set not null", ctx).scan, "確かめ済みの check (x is not null) があれば読まない"
    assert c("  ALTER TABLE t\n  ADD COLUMN y INT ;").kind == "add_column", "大文字・改行・最後の ; を気にしない"
    assert c("begin").lock is None and c("set lock_timeout = '2s'").lock is None
    try:
        c("vacuum t")
        raise AssertionError("知らない文は ValueError")
    except ValueError:
        pass


def test_3_型の書き直し():
    m = load("lint")
    assert m.type_rewrites("varchar(20)", "varchar(50)") is False
    assert m.type_rewrites("varchar(50)", "varchar(20)") is True
    assert m.type_rewrites("varchar(20)", "text") is False
    assert m.type_rewrites("text", "varchar(10)") is True
    assert m.type_rewrites("integer", "bigint") is True
    assert m.type_rewrites(None, "text") is True, "元の型が分からなければ、書き直すと見なす"


def test_4_危ない書き方を知らせる():
    m = load("lint")
    script = [
        "alter table orders rename column member_id to customer_id",
        "alter table orders alter column customer_id type bigint",
        "update orders set customer_id = 0",
        "begin",
        "create index concurrently i on orders (customer_id)",
        "commit",
        "alter table orders alter column total set not null",
    ]
    got = codes(m.lint(script, {"member_id": "integer"}))
    assert got == [(0, "breaking"), (0, "no-lock-timeout"), (1, "no-lock-timeout"), (1, "rewrite"), (2, "big-update"),
                   (4, "concurrently-in-transaction"), (6, "no-lock-timeout"), (6, "scan-blocks-writes")], got


def test_5_安全な手順なら何も出ない():
    m = load("lint")
    safe = [
        "set lock_timeout = '2s'",
        "alter table orders add column customer_id bigint",
        "update orders set customer_id = member_id where id >= 1 and id < 20001",
        "create index concurrently orders_customer on orders (customer_id)",
        "alter table orders add constraint customer_nn check (customer_id is not null) not valid",
        "alter table orders validate constraint customer_nn",
        "alter table orders alter column customer_id set not null",
        "alter table orders alter column code type varchar(80)",
    ]
    assert m.lint(safe, {"code": "varchar(40)"}) == [], codes(m.lint(safe, {"code": "varchar(40)"}))
    late = ["alter table t add column y int", "set lock_timeout = '1s'", "alter table t add column z int",
            "set lock_timeout = 0", "alter table t add column w int"]
    assert codes(m.lint(late)) == [(0, "no-lock-timeout"), (4, "no-lock-timeout")], "0 にしたら、また無いのと同じ"
    renamed = ["set lock_timeout = '1s'", "alter table t rename column a to b", "alter table t alter column b type text"]
    assert codes(m.lint(renamed, {"a": "varchar(9)"})) == [(1, "breaking")], "名前を変えた列の型も覚えておく"
