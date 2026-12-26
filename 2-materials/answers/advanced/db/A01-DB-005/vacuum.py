"""もう誰にも見えない版を消す（A01-DB-005-H2 の模範解答）。"""


def horizon(store):
    """これより小さい番号のトランザクションが消した版は、もう誰にも見えない、という境目。"""
    marks = [store.next_xid]
    for xid, tx in store.active.items():
        marks.append(xid)
        if tx.snapshot is not None:
            marks.append(tx.snapshot.xmin)
    return min(marks)


def removable(store, v, h):
    if store.status.get(v.xmin) == "aborted":
        return True
    return bool(v.xmax) and store.status.get(v.xmax) == "committed" and v.xmax < h


def stats(store):
    snap = store.take_snapshot()
    live = sum(1 for v in store.versions if store.is_visible(v, snap, 0))
    return {"versions": len(store.versions), "live": live, "dead": len(store.versions) - live}


def vacuum(store):
    """消せる版を store.versions から取り除く。{"removed", "kept_dead", "live"} を返す。"""
    h = horizon(store)
    keep = [v for v in store.versions if not removable(store, v, h)]
    removed = len(store.versions) - len(keep)
    store.versions[:] = keep
    st = stats(store)
    return {"removed": removed, "kept_dead": st["dead"], "live": st["live"]}
