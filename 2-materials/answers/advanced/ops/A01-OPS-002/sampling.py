"""A01-OPS-002-H2 模範解答：先に決めるサンプリングと、後で決めるサンプリングを比べる。"""

LIMIT = (1 << 64) - 1


def keep_by_ratio(trace_id, rate):
    """OpenTelemetry の TraceIdRatioBased と同じ：trace-id の下の 64 ビットが、rate × 2^64 より小さければ残す。"""
    return int(trace_id, 16) & LIMIT < round(rate * (LIMIT + 1))


def _root(trace, entry):
    roots = [s for s in trace if s["parent_id"] is None and s["service"] == entry]
    return roots[0] if roots else None


def head_sample(traces, rate):
    """始まりで決める。中身（失敗・遅さ）は見ない。"""
    return {tid for tid in traces if keep_by_ratio(tid, rate)}


def tail_sample(traces, rate, slow_ms, entry="gateway"):
    """全部そろってから決める。失敗を含むもの・入口が slow_ms 以上のものは全部残し、残りは rate で。"""
    kept = set()
    for tid, t in traces.items():
        r = _root(t, entry)
        err = any(s["status"] == "error" for s in t)
        slow = r is not None and (r["end_ns"] - r["start_ns"]) / 1e6 >= slow_ms
        if err or slow or keep_by_ratio(tid, rate):
            kept.add(tid)
    return kept


def evaluate(kept, traces, slow_ms, entry="gateway"):
    """残したトレースの数・スパンの数と、失敗・遅いトレースをいくつ残せたか。"""
    errs = {tid for tid, t in traces.items() if any(s["status"] == "error" for s in t)}
    slow = set()
    for tid, t in traces.items():
        r = _root(t, entry)
        if r is not None and (r["end_ns"] - r["start_ns"]) / 1e6 >= slow_ms:
            slow.add(tid)
    total_spans = sum(len(t) for t in traces.values())
    kept_spans = sum(len(traces[tid]) for tid in kept)
    return {"traces": len(kept), "spans": kept_spans, "spans_pct": round(100 * kept_spans / total_spans, 1),
            "errors": [len(errs & kept), len(errs)], "slow": [len(slow & kept), len(slow)]}


def buffer_needed(spans, wait_ms):
    """後で決めるとき、最後のスパンが終わってから wait_ms 待つとすると、同時にいくつのスパンを持っている必要があるか（最大）。"""
    by = {}
    for s in spans:
        a, b = by.get(s["trace_id"], (s["start_ns"], s["end_ns"]))
        by[s["trace_id"]] = (min(a, s["start_ns"]), max(b, s["end_ns"]))
    count = {}
    for s in spans:
        count[s["trace_id"]] = count.get(s["trace_id"], 0) + 1
    ev = []
    for tid, (a, b) in by.items():
        ev.append((a, count[tid]))
        ev.append((b + wait_ms * 1_000_000, -count[tid]))
    ev.sort()
    cur = best = 0
    for _, d in ev:
        cur += d
        best = max(best, cur)
    return best
