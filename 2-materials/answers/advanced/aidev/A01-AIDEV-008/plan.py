"""A01-AIDEV-008-H1 模範解答：大きな機能の計画を、依存の図として確かめ、並べ、日数を見積もる。"""

import heapq
import json
from pathlib import Path


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))["tasks"]


def find_cycle(tasks):
    """依存の輪を 1 つ見つけて、[T7, T9, T7] のように返す。なければ None。"""
    deps = {t["id"]: [d for d in t["deps"] if d in {x["id"] for x in tasks}] for t in tasks}
    color = {k: 0 for k in deps}
    stack = []

    def dfs(v):
        color[v] = 1
        stack.append(v)
        for w in sorted(deps[v]):
            if color[w] == 1:
                return stack[stack.index(w):] + [w]
            if color[w] == 0:
                found = dfs(w)
                if found:
                    return found
        stack.pop()
        color[v] = 2
        return None
    for v in sorted(deps):
        if color[v] == 0:
            found = dfs(v)
            if found:
                return found
    return None


def validate(tasks, max_days=3):
    """[(code, task_id, message)]。duplicate・missing-dep・cycle・too-big・big-bang。"""
    out, seen = [], set()
    ids = [t["id"] for t in tasks]
    for t in tasks:
        if t["id"] in seen:
            out.append(("duplicate", t["id"], f"{t['id']} が 2 回あります"))
        seen.add(t["id"])
    for t in tasks:
        for d in t["deps"]:
            if d not in ids:
                out.append(("missing-dep", t["id"], f"{t['id']} が待つ {d} が、計画にありません"))
    cyc = find_cycle(tasks)
    if cyc:
        out.append(("cycle", cyc[0], "依存が輪になっています：" + " → ".join(cyc)))
    for t in tasks:
        if t["days"] > max_days:
            out.append(("too-big", t["id"], f"{t['id']} は {t['days']} 日。{max_days} 日以内に分けてください"))
    rel = [t for t in tasks if t.get("area") == "release"]
    if len(rel) == 1 and len([t for t in tasks if t.get("area") != "release"]) >= 5:
        out.append(("big-bang", rel[0]["id"], f"本番に出すのが {rel[0]['id']} の 1 回だけです。段階を分けてください"))
    return out


def topo(tasks):
    """依存を守る順番。同時に始められるものは id の順。輪があれば ValueError。"""
    deps = {t["id"]: set(t["deps"]) for t in tasks}
    missing = {d for ds in deps.values() for d in ds} - set(deps)
    if missing:
        raise ValueError(f"計画にない依存があります：{sorted(missing)}")
    rev = {k: [] for k in deps}
    for k, ds in deps.items():
        for d in ds:
            rev[d].append(k)
    indeg = {k: len(ds) for k, ds in deps.items()}
    ready = [k for k, n in indeg.items() if n == 0]
    heapq.heapify(ready)
    order = []
    while ready:
        v = heapq.heappop(ready)
        order.append(v)
        for w in rev[v]:
            indeg[w] -= 1
            if indeg[w] == 0:
                heapq.heappush(ready, w)
    if len(order) != len(deps):
        raise ValueError("依存が輪になっています：" + " → ".join(find_cycle(tasks) or []))
    return order


def critical_path(tasks):
    """(日数, [id, ...])。いちばん長い依存の鎖。人を何人足しても、これより早くは終わらない。"""
    by = {t["id"]: t for t in tasks}
    finish, prev = {}, {}
    for v in topo(tasks):
        best = max(by[v]["deps"], key=lambda d: (finish[d], d), default=None)
        finish[v] = (finish[best] if best else 0) + by[v]["days"]
        prev[v] = best
    end = max(finish, key=lambda k: (finish[k], k))
    path = [end]
    while prev[path[-1]]:
        path.append(prev[path[-1]])
    return finish[end], path[::-1]


def schedule(tasks, workers):
    """workers 人で、始められる仕事から順に取る（同時に始められるなら、残りの鎖が長いものから）。
    (かかる日数, [{id, worker, start, end}])。"""
    by = {t["id"]: t for t in tasks}
    order = topo(tasks)
    tail = {}
    for v in reversed(order):
        nxt = [w for w in by if v in by[w]["deps"]]
        tail[v] = by[v]["days"] + max((tail[w] for w in nxt), default=0)
    done_at, free, plan = {}, [0] * workers, []
    left = set(order)
    while left:
        ready = [v for v in left if all(d in done_at for d in by[v]["deps"])]
        v = max(ready, key=lambda v: (tail[v], -order.index(v)))
        earliest = max((done_at[d] for d in by[v]["deps"]), default=0)
        w = min(range(workers), key=lambda i: (max(free[i], earliest), i))
        start = max(free[w], earliest)
        end = start + by[v]["days"]
        free[w] = end
        done_at[v] = end
        plan.append({"id": v, "worker": w + 1, "start": start, "end": end})
        left.remove(v)
    return max(done_at.values()), sorted(plan, key=lambda p: (p["start"], p["worker"]))
