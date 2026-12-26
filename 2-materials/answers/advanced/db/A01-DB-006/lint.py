"""表を変える SQL を読んで、取るロック・表の書き直し・全部を読むかを判定し、危ない書き方を知らせる（A01-DB-006-H1 の模範解答）。"""

import re
from dataclasses import dataclass, field

AEL = "AccessExclusiveLock"
VOLATILE = ("random(", "gen_random_uuid(", "clock_timestamp(", "timeofday(", "nextval(")
WRITE_BLOCKING = {AEL, "ExclusiveLock", "ShareRowExclusiveLock", "ShareLock"}


@dataclass
class Info:
    kind: str
    lock: str | None
    rewrite: bool = False
    scan: bool = False
    column: str | None = None


@dataclass
class Finding:
    index: int          # 何番目の文か（0 から）
    code: str
    message: str


@dataclass
class Context:
    types: dict = field(default_factory=dict)              # 列 → 型（小文字）
    not_null_checked: set = field(default_factory=set)      # check (列 is not null) を確かめ済みの列
    pending_checks: dict = field(default_factory=dict)      # まだ確かめていない check 制約の名前 → 列


def norm(sql):
    return re.sub(r"\s+", " ", sql.strip().rstrip(";")).lower()


def _varchar(t):
    m = re.fullmatch(r"(?:varchar|character varying)\((\d+)\)", t)
    return int(m.group(1)) if m else None


def type_rewrites(old, new):
    """old から new に変えると、表の書き直しがいるか（分からなければ、いると見なす）。"""
    if old is None:
        return True
    if old == new:
        return False
    if new == "text" and (old == "text" or _varchar(old) is not None):
        return False
    a, b = _varchar(old), _varchar(new)
    return not (a is not None and b is not None and b >= a)


def classify(sql, ctx=None):
    ctx = ctx or Context()
    s = norm(sql)
    if s in ("begin", "commit", "rollback") or s.startswith(("begin ", "start transaction")):
        return Info(s.split()[0] if s != "start transaction" else "begin", None)
    if s.startswith(("set ", "reset ")):
        return Info("set", None)
    m = re.match(r"create (unique )?index (concurrently )?", s)
    if m:
        return Info("create_index", "ShareUpdateExclusiveLock" if m.group(2) else "ShareLock", scan=True)
    if s.startswith("update "):
        return Info("update", "RowExclusiveLock", scan=" where " not in s)
    m = re.match(r"alter table (?:only )?(\w+) (.*)$", s)
    if not m:
        raise ValueError(f"知らない文：{sql}")
    rest = m.group(2)
    if (m2 := re.match(r"add column (?:if not exists )?(\w+) (.+)$", rest)):
        col, spec = m2.groups()
        rewrite = any(v in spec for v in VOLATILE) or "generated always as" in spec and spec.endswith("stored")
        return Info("add_column", AEL, rewrite=rewrite, column=col)
    if (m2 := re.match(r"alter column (\w+) (?:set data )?type (.+?)(?: using .*)?$", rest)):
        col, new = m2.groups()
        return Info("alter_type", AEL, rewrite=type_rewrites(ctx.types.get(col), new.strip()), column=col)
    if (m2 := re.match(r"alter column (\w+) set not null$", rest)):
        col = m2.group(1)
        return Info("set_not_null", AEL, scan=col not in ctx.not_null_checked, column=col)
    if (m2 := re.match(r"alter column (\w+) (set default .*|drop default|drop not null)$", rest)):
        return Info("set_default", AEL, column=m2.group(1))
    if re.match(r"add constraint \w+ foreign key", rest):
        return Info("add_fk", "ShareRowExclusiveLock", scan=not rest.endswith("not valid"))
    if re.match(r"add constraint \w+ check", rest):
        return Info("add_check", AEL, scan=not rest.endswith("not valid"))
    if rest.startswith("validate constraint "):
        return Info("validate", "ShareUpdateExclusiveLock", scan=True)
    if (m2 := re.match(r"rename column (\w+) to (\w+)$", rest)):
        return Info("rename_column", AEL, column=m2.group(1))
    if rest.startswith("rename to "):
        return Info("rename_table", AEL)
    if (m2 := re.match(r"drop column (?:if exists )?(\w+)", rest)):
        return Info("drop_column", AEL, column=m2.group(1))
    raise ValueError(f"知らない文：{sql}")


def _learn(sql, info, ctx):
    """文を流したあとの状態（列の型・確かめた check）を覚える。"""
    s = norm(sql)
    if info.kind == "add_column":
        m = re.match(r"alter table (?:only )?\w+ add column (?:if not exists )?\w+ ([a-z]+(?:\(\d+\))?)", s)
        if m:
            ctx.types[info.column] = m.group(1)
    elif info.kind == "alter_type":
        m = re.search(r"type (.+?)(?: using .*)?$", s)
        ctx.types[info.column] = m.group(1).strip()
    elif info.kind == "add_check":
        m = re.search(r"add constraint (\w+) check \(\s*(\w+) is not null\s*\)( not valid)?$", s)
        if m:
            name, col, nv = m.groups()
            if nv:
                ctx.pending_checks[name] = col
            else:
                ctx.not_null_checked.add(col)
    elif info.kind == "validate":
        name = s.split()[-1]
        if name in ctx.pending_checks:
            ctx.not_null_checked.add(ctx.pending_checks.pop(name))
    elif info.kind == "rename_column":
        old, new = re.search(r"rename column (\w+) to (\w+)$", s).groups()
        if old in ctx.types:
            ctx.types[new] = ctx.types.pop(old)


def lint(statements, types=None):
    ctx = Context(types={k: v.lower() for k, v in (types or {}).items()})
    out = []
    timeout = False
    in_tx = False
    for i, sql in enumerate(statements):
        info = classify(sql, ctx)
        s = norm(sql)
        if info.kind == "set" and s.startswith("set lock_timeout"):
            timeout = not re.search(r"=\s*'?0'?$|to\s*'?0'?$", s)
        if info.kind == "begin":
            in_tx = True
        if info.kind in ("commit", "rollback"):
            in_tx = False
        if info.rewrite:
            out.append(Finding(i, "rewrite", "表を全部書き直す。そのあいだ表を全部ロックする"))
        if info.scan and info.lock in WRITE_BLOCKING:
            out.append(Finding(i, "scan-blocks-writes", "書きこみを止めたまま、表を全部読む"))
        if info.kind in ("rename_column", "rename_table", "drop_column"):
            out.append(Finding(i, "breaking", "古い版のアプリが使う名前がなくなる。足す → 移す → 消す の段階に分ける"))
        if info.lock == AEL and not timeout:
            out.append(Finding(i, "no-lock-timeout", "lock_timeout がないと、待つあいだ後ろの全員を止める"))
        if info.kind == "create_index" and info.lock == "ShareUpdateExclusiveLock" and in_tx:
            out.append(Finding(i, "concurrently-in-transaction", "CONCURRENTLY はトランザクションの中で流せない"))
        if info.kind == "update" and info.scan:
            out.append(Finding(i, "big-update", "表の全部の行を1つのトランザクションで更新する。少しずつに分ける"))
        _learn(sql, info, ctx)
    return out
