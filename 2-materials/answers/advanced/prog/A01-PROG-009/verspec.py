"""バージョンの比べ方と、依存の解決（A01-PROG-009-H2 の模範解答）。"""

import re
from dataclasses import dataclass
from functools import total_ordering

_V = re.compile(r"^(\d+(?:\.\d+)*)(?:(a|b|rc)(\d+))?(?:\.post(\d+))?$")
PHASE = {"a": 0, "b": 1, "rc": 2}


@total_ordering
@dataclass(frozen=True, eq=False)
class Version:
    release: tuple
    pre: tuple | None = None      # ("rc", 1) など
    post: int | None = None

    @classmethod
    def parse(cls, s):
        m = _V.match(s.strip())
        if not m:
            raise ValueError(f"バージョンとして読めない：{s}")
        rel = tuple(int(x) for x in m.group(1).split("."))
        pre = (m.group(2), int(m.group(3))) if m.group(2) else None
        return cls(rel, pre, int(m.group(4)) if m.group(4) else None)

    @property
    def is_pre(self):
        return self.pre is not None

    def _key(self):
        rel = list(self.release)
        while len(rel) > 1 and rel[-1] == 0:
            rel.pop()
        pre = (PHASE[self.pre[0]], self.pre[1]) if self.pre else (3, 0)
        return (tuple(rel), pre, -1 if self.post is None else self.post)

    def __eq__(self, other):
        return self._key() == other._key()

    def __lt__(self, other):
        return self._key() < other._key()

    def __hash__(self):
        return hash(self._key())

    def __str__(self):
        s = ".".join(map(str, self.release))
        if self.pre:
            s += f"{self.pre[0]}{self.pre[1]}"
        if self.post is not None:
            s += f".post{self.post}"
        return s


def _pad(rel, n):
    return tuple(rel) + (0,) * (n - len(rel))


class Spec:
    """「>=2.0,<3」のような条件。カンマはすべて満たす（かつ）。"""

    _C = re.compile(r"^(~=|==|!=|<=|>=|<|>)\s*(.+)$")

    def __init__(self, text=""):
        self.text = text.strip()
        self.clauses = []
        for part in filter(None, (p.strip() for p in self.text.split(","))):
            m = self._C.match(part)
            if not m:
                raise ValueError(f"条件として読めない：{part}")
            op, v = m.groups()
            if v.endswith(".*"):
                if op not in ("==", "!="):
                    raise ValueError(f".* は == と != だけ：{part}")
                self.clauses.append((op + "*", tuple(int(x) for x in v[:-2].split("."))))
                continue
            ver = Version.parse(v)
            if op == "~=":
                if len(ver.release) < 2:
                    raise ValueError("~= には2つ以上の数が要る")
                self.clauses.append((">=", ver))
                self.clauses.append(("==*", ver.release[:-1]))
            else:
                self.clauses.append((op, ver))

    def _ok(self, op, x, v):
        if op == "==*" or op == "!=*":
            hit = _pad(v.release, len(x))[: len(x)] == x
            return hit if op == "==*" else not hit
        if op == "==":
            return v == x
        if op == "!=":
            return v != x
        if op == "<=":
            return v <= x
        if op == ">=":
            return v >= x
        if op == "<":
            # <2.0 は 2.0rc1 を含まない（2.0 の pre-release は「2.0 より前」と見なさない）
            return v < x and not (v.is_pre and not x.is_pre and x.post is None and _pad(v.release, 9) == _pad(x.release, 9))
        if op == ">":
            return v > x and not (v.post is not None and x.post is None and
                                  _pad(v.release, 9) == _pad(x.release, 9) and v.pre == x.pre)
        raise AssertionError(op)

    def mentions_pre(self):
        """!= 以外の条件に pre-release が書かれているか（「除く」は、pre-release を求めたことにならない）。"""
        return any(isinstance(x, Version) and x.is_pre and op != "!=" for op, x in self.clauses)

    def contains(self, v, pre=False):
        v = Version.parse(v) if isinstance(v, str) else v
        if v.is_pre and not pre and not self.mentions_pre():
            return False
        return all(self._ok(op, x, v) for op, x in self.clauses)

    def __str__(self):
        return self.text or "（なんでも）"


def norm(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def parse_req(s):
    m = re.match(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*(.*)$", s)
    if not m:
        raise ValueError(f"依存として読めない：{s}")
    return norm(m.group(1)), Spec(m.group(2))


class ResolutionError(Exception):
    pass


def resolve(index, requirements, pre=False):
    """index = {名前: {バージョン: [依存, ...]}}。いちばん新しい組み合わせを探し、{名前: バージョン} を返す。"""
    index = {norm(k): v for k, v in index.items()}
    worst = [None]

    def fail(name, specs):
        """いちばん多くの条件がぶつかった失敗を覚えておく（説明に使う）。"""
        if worst[0] is None or len(specs) >= worst[0][0]:
            why = "、".join(f"{who} が {s}" for who, s in specs)
            worst[0] = (len(specs), f"{name} に合うバージョンがない（{why} を求めている）")

    def solve(pins, cons, order):
        todo = [n for n in order if n not in pins]
        if not todo:
            return dict(pins)
        name = todo[0]
        if name not in index:
            raise ResolutionError(f"{name} は見つからない")
        specs = cons[name]
        cands = sorted((Version.parse(v) for v in index[name]), reverse=True)
        cands = [v for v in cands if all(s.contains(v, pre) for _, s in specs)]
        if not cands:
            fail(name, specs)
            return None
        for v in cands:
            vs = next(k for k in index[name] if Version.parse(k) == v)
            new_cons = {k: list(x) for k, x in cons.items()}
            new_order = list(order)
            for r in index[name][vs]:
                dn, ds = parse_req(r)
                new_cons.setdefault(dn, []).append((f"{name} {vs}", ds))
                if dn not in new_order:
                    new_order.append(dn)
                if dn in pins and not ds.contains(pins[dn], pre):
                    fail(dn, new_cons[dn])
                    break
            else:
                got = solve({**pins, name: vs}, new_cons, new_order)
                if got is not None:
                    return got
        return None

    cons, order = {}, []
    for r in requirements:
        n, s = parse_req(r)
        cons.setdefault(n, []).append(("あなた", s))
        if n not in order:
            order.append(n)
    got = solve({}, cons, order)
    if got is None:
        raise ResolutionError(worst[0][1] if worst[0] else "解けない")
    return got
