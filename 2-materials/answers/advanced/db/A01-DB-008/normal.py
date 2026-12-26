"""A01-DB-008-H1 の模範解答：関数従属を見つけ、候補キーと第3正規形の違反を調べ、表を分ける。

関数従属は (lhs, rhs) の組で表す。lhs は列名のタプル、rhs は列名1つ。
行は {列名: 値} の辞書。
"""

from itertools import combinations


def _vals(row, cols):
    return tuple(row[c] for c in cols)


def conflicts(rows, lhs, rhs):
    """lhs の値が同じなのに rhs の値が2つ以上ある lhs の値（タプル）を、並べて返す。"""
    seen = {}
    for r in rows:
        seen.setdefault(_vals(r, lhs), set()).add(r[rhs])
    return sorted(k for k, v in seen.items() if len(v) > 1)


def holds(rows, lhs, rhs):
    return not conflicts(rows, lhs, rhs)


def find_fds(rows, cols=None, max_lhs=2):
    """データで成り立つ、いちばん小さい関数従属を全部。

    lhs は cols の順に並べたタプル（1〜max_lhs 列）。rhs は lhs に入っていない列。
    lhs のどの真部分集合（空は除く）でも rhs が決まらないものだけを入れる。
    返す順は、lhs の長さ・cols での位置・rhs の cols での位置。
    """
    cols = list(cols or rows[0].keys())
    found = []
    for n in range(1, max_lhs + 1):
        for lhs in combinations(cols, n):
            for rhs in cols:
                if rhs in lhs:
                    continue
                if any((sub, rhs) in found for k in range(1, n) for sub in combinations(lhs, k)):
                    continue
                if holds(rows, lhs, rhs):
                    found.append((lhs, rhs))
    return found


def closure(attrs, fds):
    """attrs から関数従属でたどれる列の集合。"""
    got = set(attrs)
    changed = True
    while changed:
        changed = False
        for lhs, rhs in fds:
            if rhs not in got and set(lhs) <= got:
                got.add(rhs)
                changed = True
    return got


def candidate_keys(cols, fds):
    """いちばん小さいキー（closure が全列になる列の組）を全部。各キーは cols の順のタプル。短い順・cols の順。"""
    cols = list(cols)
    keys = []
    for n in range(1, len(cols) + 1):
        for c in combinations(cols, n):
            if any(set(k) <= set(c) for k in keys):
                continue
            if closure(c, fds) >= set(cols):
                keys.append(c)
    return keys


def violations(cols, fds):
    """第3正規形を崩している関数従属。

    lhs がスーパーキーでなく、rhs がどの候補キーにも入らない（キーの一部でない）もの。
    kind は、lhs がある候補キーの真部分集合なら "partial"（部分従属）、そうでなければ "transitive"（推移従属）。
    {"fd": (lhs, rhs), "kind": ...} のリストを、fds の順で返す。
    """
    keys = candidate_keys(cols, fds)
    prime = {c for k in keys for c in k}
    out = []
    for lhs, rhs in fds:
        if rhs in lhs or rhs in prime or closure(lhs, fds) >= set(cols):
            continue
        kind = "partial" if any(set(lhs) < set(k) for k in keys) else "transitive"
        out.append({"fd": (lhs, rhs), "kind": kind})
    return out


def minimal_cover(fds):
    """lhs の余分な列を除き、ほかの関数従属から導ける関数従属を除く（順は保つ）。"""
    fds = [(tuple(l), r) for l, r in fds if r not in l]
    out = []
    for lhs, rhs in fds:
        lhs = list(lhs)
        for a in list(lhs):
            if len(lhs) > 1 and rhs in closure([x for x in lhs if x != a], fds):
                lhs.remove(a)
        fd = (tuple(lhs), rhs)
        if fd not in out:
            out.append(fd)
    i = 0
    while i < len(out):
        rest = out[:i] + out[i + 1:]
        if out[i][1] in closure(out[i][0], rest):
            out = rest
        else:
            i += 1
    return out


def decompose(cols, fds):
    """第3正規形への分け方（合成）。表は列名のタプル（cols の順）。

    1. minimal_cover の関数従属を lhs ごとにまとめ、lhs と rhs を1つの表にする（lhs が最初に出た順）
    2. どの表にも候補キーが入っていなければ、最初の候補キーの表を足す
    3. ほかの表に含まれる表を除く
    """
    cols = list(cols)
    order = lambda s: tuple(c for c in cols if c in s)  # noqa: E731
    groups = {}
    for lhs, rhs in minimal_cover(fds):
        groups.setdefault(lhs, set(lhs)).add(rhs)
    tables = [order(s) for s in groups.values()]
    keys = candidate_keys(cols, fds)
    if not any(set(k) <= set(t) for k in keys for t in tables):
        tables.append(order(keys[0]))
    return [t for i, t in enumerate(tables) if not any(i != j and set(t) < set(u) for j, u in enumerate(tables))]


def project(rows, cols):
    """cols だけを取り出し、重なりを除いた行（辞書）のリスト。"""
    seen, out = set(), []
    for r in rows:
        v = _vals(r, cols)
        if v not in seen:
            seen.add(v)
            out.append(dict(zip(cols, v)))
    return out


def natural_join(a, b):
    if not a or not b:
        return []
    common = [c for c in a[0] if c in b[0]]
    idx = {}
    for r in b:
        idx.setdefault(_vals(r, common), []).append(r)
    return [{**x, **y} for x in a for y in idx.get(_vals(x, common), [])]


def lossless(rows, parts):
    """parts の表に分けて、つなぎ直すと、元の行の集合と同じになるか。"""
    cols = list(rows[0])
    joined = project(rows, parts[0])
    for p in parts[1:]:
        joined = natural_join(joined, project(rows, p))
    return {_vals(r, cols) for r in joined} == {_vals(r, cols) for r in rows}
