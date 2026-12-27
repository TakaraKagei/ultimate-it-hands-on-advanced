"""A01-WEB-007-H2 模範解答：画面の部品の木を作り、前と後の違い（差分）を最小の操作にする。"""

from dataclasses import dataclass, field
from html import escape


@dataclass
class El:
    tag: str
    props: dict = field(default_factory=dict)
    children: list = field(default_factory=list)

    @property
    def key(self):
        return self.props.get("key")


def h(tag, props=None, *children):
    flat = []
    for c in children:
        flat.extend(c if isinstance(c, list) else [c])
    return El(tag, dict(props or {}), [c if isinstance(c, El) else str(c) for c in flat])


def render(node):
    """HTML の文字列。文字はエスケープする。key は出さない。"""
    if isinstance(node, str):
        return escape(node)
    attrs = "".join(f' {k}="{escape(str(v))}"' for k, v in node.props.items() if k != "key")
    return f"<{node.tag}{attrs}>" + "".join(render(c) for c in node.children) + f"</{node.tag}>"


def _lis(seq):
    """増えていく、いちばん長い並び（の位置の集合）。-1 は数えない。"""
    best, prev, ends = [], [-1] * len(seq), []
    for i, v in enumerate(seq):
        if v < 0:
            continue
        lo, hi = 0, len(ends)
        while lo < hi:
            mid = (lo + hi) // 2
            if seq[ends[mid]] < v:
                lo = mid + 1
            else:
                hi = mid
        prev[i] = ends[lo - 1] if lo else -1
        if lo == len(ends):
            ends.append(i)
        else:
            ends[lo] = i
    i = ends[-1] if ends else -1
    while i >= 0:
        best.append(i)
        i = prev[i]
    return set(best)


def diff(old, new, path=()):
    """old を new に変える操作のリスト。(操作, 位置, 中身)。"""
    if old is None:
        return [("create", path, new)]
    if new is None:
        return [("remove", path, None)]
    if isinstance(old, str) or isinstance(new, str):
        if isinstance(old, str) and isinstance(new, str):
            return [] if old == new else [("set_text", path, new)]
        return [("replace", path, new)]
    if old.tag != new.tag or old.key != new.key:
        return [("replace", path, new)]
    ops = []
    for k, v in new.props.items():
        if k != "key" and old.props.get(k) != v:
            ops.append(("set_prop", path, (k, v)))
    for k in old.props:
        if k not in new.props:
            ops.append(("remove_prop", path, k))
    keyed = all(isinstance(c, El) and c.key is not None for c in old.children + new.children)
    if keyed and (old.children or new.children):
        old_at = {c.key: i for i, c in enumerate(old.children)}
        new_keys = {c.key for c in new.children}
        for c in old.children:
            if c.key not in new_keys:
                ops.append(("remove", path + (old_at[c.key],), None))
        survivors = [c for c in old.children if c.key in new_keys]
        order = {c.key: i for i, c in enumerate(survivors)}
        seq = [order.get(c.key, -1) for c in new.children]
        stay = _lis(seq)
        for i, c in enumerate(new.children):
            if c.key not in old_at:
                ops.append(("create", path + (i,), c))
                continue
            if i not in stay:
                ops.append(("move", path + (i,), c.key))
            ops += diff(old.children[old_at[c.key]], c, path + (i,))
    else:
        for i in range(max(len(old.children), len(new.children))):
            o = old.children[i] if i < len(old.children) else None
            n = new.children[i] if i < len(new.children) else None
            ops += diff(o, n, path + (i,))
    return ops


def count(ops):
    """操作の種類ごとの数。"""
    out = {}
    for op, _, _ in ops:
        out[op] = out.get(op, 0) + 1
    return out

