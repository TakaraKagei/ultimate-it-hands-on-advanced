"""コンテナの中で、メモリの使われ方を測る（exp_memory.py が呼ぶ）。"""

import gc
import json
import shutil
import sys
import time
import tracemalloc
import weakref
from collections import namedtuple
from dataclasses import dataclass
from pathlib import Path

SRC = Path("/repo/1-workspace/04-prog/02-memory")
ANS = Path("/repo/2-materials/answers/advanced/prog/A01-PROG-002")
W = Path("/tmp/mem")


def traced(build):
    gc.collect()
    tracemalloc.start()
    obj = build()
    cur = tracemalloc.get_traced_memory()[0]
    tracemalloc.stop()
    return obj, cur


def main():
    shutil.copytree(SRC, W)
    for f in ("memsize.py", "stream.py"):
        shutil.copy(ANS / f, W / f)
    sys.path[:0] = [str(W), str(W / "tools"), str(W / "review")]
    import make_log
    import memsize
    import session_cache
    res = {"python": sys.version.split()[0], "gc_threshold": gc.get_threshold()}

    # 1. 行の形とメモリ（100万行、文字は共有）
    src = [json.loads(x) for x in make_log.lines(1000000)]
    for d in src:
        d["store"], d["path"] = sys.intern(d["store"]), sys.intern(d["path"])
    NT = namedtuple("NT", "store path status ms")

    class Plain:
        def __init__(self, store, path, status, ms):
            self.store, self.path, self.status, self.ms = store, path, status, ms

    @dataclass(slots=True)
    class DC:
        store: str
        path: str
        status: int
        ms: int

    kinds = {
        "dict": lambda: [{"store": d["store"], "path": d["path"], "status": d["status"], "ms": d["ms"]} for d in src],
        "class": lambda: [Plain(d["store"], d["path"], d["status"], d["ms"]) for d in src],
        "namedtuple": lambda: [NT(d["store"], d["path"], d["status"], d["ms"]) for d in src],
        "tuple": lambda: [(d["store"], d["path"], d["status"], d["ms"]) for d in src],
        "slots": lambda: [memsize.Row(d["store"], d["path"], d["status"], d["ms"]) for d in src],
        "dataclass_slots": lambda: [DC(d["store"], d["path"], d["status"], d["ms"]) for d in src],
    }
    res["layout_mib"] = {}
    for k, fn in kinds.items():
        obj, cur = traced(fn)
        res["layout_mib"][k] = round(cur / 2**20, 1)
        del obj
    res["one_row_deep"] = {"dict": memsize.deep_size(src[0]), "slots": memsize.deep_size(memsize.to_row(src[0]))}
    del src
    gc.collect()

    # 2. 全部読む・少しずつ読むは、exp_memory.py が別のコンテナで測る

    # 3. 循環する参照
    lines = list(make_log.lines(100000))
    gc.collect()
    tracemalloc.start()
    session_cache.SEEN.clear()
    gc.disable()
    t = time.perf_counter()
    members = {}
    for line in lines:
        row = json.loads(line)
        m = members.setdefault(row["member"], session_cache.Member(row["member"]))
        session_cache.Visit(m, row)
    res["cycle_build_s"] = round(time.perf_counter() - t, 3)
    after_build = tracemalloc.get_traced_memory()[0]
    del members, m
    after_del = tracemalloc.get_traced_memory()[0]
    found = gc.collect()
    after_gc = tracemalloc.get_traced_memory()[0]
    gc.enable()
    tracemalloc.stop()
    res["cycle"] = {"built_mib": round(after_build / 2**20, 1), "after_del_mib": round(after_del / 2**20, 1),
                    "after_gc_mib": round(after_gc / 2**20, 1), "gc_found": found}

    # 弱い参照なら、すぐに消える
    class Member2:
        def __init__(self, mid):
            self.mid, self.visits = mid, []

    class Visit2:
        __slots__ = ("_member", "row")

        def __init__(self, member, row):
            self._member, self.row = weakref.ref(member), row
            member.visits.append(self)

    gc.collect()
    tracemalloc.start()
    gc.disable()
    members = {}
    for line in lines:
        row = json.loads(line)
        m = members.get(row["member"])
        if m is None:
            m = members[row["member"]] = Member2(row["member"])
        Visit2(m, row)
    b = tracemalloc.get_traced_memory()[0]
    del members, m
    a = tracemalloc.get_traced_memory()[0]
    found2 = gc.collect()
    gc.enable()
    tracemalloc.stop()
    res["weak"] = {"built_mib": round(b / 2**20, 1), "after_del_mib": round(a / 2**20, 1), "gc_found": found2}

    # 4. 山田さんの版：gc.collect の時間と、SEEN が増え続けること
    gc.collect()
    for collect in (True, False):
        src_code = (W / "review/session_cache.py").read_text()
        if not collect:
            src_code = src_code.replace("        if i % 1000 == 0:\n            gc.collect()\n", "")
        ns = {}
        exec(compile(src_code, "session_cache.py", "exec"), ns)
        t = time.perf_counter()
        ns["run"](lines)
        res[f"yamada_{'collect' if collect else 'nocollect'}_s"] = round(time.perf_counter() - t, 3)
    tracemalloc.start()
    session_cache.SEEN.clear()
    grow = []
    for day in range(3):
        session_cache.run(list(make_log.lines(30000, seed=100 + day)))
        gc.collect()
        grow.append(round(tracemalloc.get_traced_memory()[0] / 2**20, 1))
    tracemalloc.stop()
    res["yamada_seen_mib"] = grow
    res["yamada_seen_len"] = len(session_cache.SEEN)
    print("JSON:" + json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
