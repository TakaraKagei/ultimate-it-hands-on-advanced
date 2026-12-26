"""A01-DATA-003-H1 模範解答：仕事のつながり（DAG）を調べる。deps は {仕事: [先に終わっている仕事]}。"""


def toposort(deps):
    """先に終わるべき仕事が前に来る順。同時に選べるときは、名前の順。輪があれば ValueError。"""
    indeg = {t: len(set(p)) for t, p in deps.items()}
    children = {t: [] for t in deps}
    for t, ps in deps.items():
        for p in set(ps):
            children[p].append(t)
    ready = sorted(t for t, n in indeg.items() if n == 0)
    order = []
    while ready:
        t = ready.pop(0)
        order.append(t)
        for c in children[t]:
            indeg[c] -= 1
            if indeg[c] == 0:
                ready.append(c)
        ready.sort()
    if len(order) != len(deps):
        raise ValueError(f"輪があります：{find_cycle(deps)}")
    return order


def find_cycle(deps):
    """輪を 1 つ、[a, b, ..., a] の形で返す（名前の順に探して最初に見つかったもの）。なければ None。"""
    color = {t: 0 for t in deps}        # 0 まだ・1 調べている途中・2 済み
    stack = []

    def visit(t):
        color[t] = 1
        stack.append(t)
        for p in sorted(deps[t]):
            if color[p] == 1:
                return stack[stack.index(p):] + [p]
            if color[p] == 0:
                c = visit(p)
                if c:
                    return c
        stack.pop()
        color[t] = 2
        return None

    for t in sorted(deps):
        if color[t] == 0:
            c = visit(t)
            if c:
                return c
    return None


def levels(deps):
    """同時に動かせる仕事の組を、順に [[...], [...], ...]（組の中は名前の順）。"""
    depth = {}
    for t in toposort(deps):
        depth[t] = 1 + max((depth[p] for p in deps[t]), default=-1)
    out = [[] for _ in range(max(depth.values()) + 1)]
    for t, d in depth.items():
        out[d].append(t)
    return [sorted(x) for x in out]


def downstream(deps, task):
    """task が失敗したら影響を受ける、後ろの仕事すべて（名前の順）。"""
    children = {t: [c for c, ps in deps.items() if t in ps] for t in deps}
    seen, todo = set(), [task]
    while todo:
        for c in children[todo.pop()]:
            if c not in seen:
                seen.add(c)
                todo.append(c)
    return sorted(seen)


def critical_path(deps, minutes):
    """(全部終わるまでの最短の分, その道すじ)。同時に動かせる仕事は同時に動かすとする。"""
    finish, prev = {}, {}
    for t in toposort(deps):
        best = max(deps[t], key=lambda p: (finish[p], p), default=None)
        finish[t] = minutes[t] + (finish[best] if best else 0)
        prev[t] = best
    end = max(finish, key=lambda t: (finish[t], t))
    path = [end]
    while prev[path[-1]]:
        path.append(prev[path[-1]])
    return finish[end], path[::-1]
