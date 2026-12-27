"""A01-ARCH-007-H2 模範解答：あふれた頼みを、どこで断るか（ロードシェディング）。H1 の ratelimit.py を使う。"""

from collections import deque

from ratelimit import TokenBucket

MODES = ("unbounded", "bounded", "per_client")


def simulate(mode, arrivals, capacity, queue_limit=50, deadline=1.0, client_rate=5.0, client_burst=10):
    """arrivals：[(時刻, クライアント名), ...]。サーバーは 1 秒に capacity 件を、来た順に 1 件ずつ処理する。
    unbounded：全部ならべる。bounded：待ちが queue_limit 件なら断る。per_client：クライアントごとのトークンバケットのあとで bounded。
    返事が deadline 秒より遅いと、クライアントはあきらめている（timeout）。そのぶんの処理は無駄（wasted）。"""
    if mode not in MODES:
        raise ValueError(f"mode は {MODES} のどれか：{mode}")
    service = 1.0 / capacity
    queue = deque()
    free_at = 0.0
    buckets = {}
    clients = {}
    wasted = 0

    def stat(c):
        return clients.setdefault(c, {"ok": 0, "rejected": 0, "timeout": 0, "lat": [], "log": []})

    def serve_until(t):
        nonlocal free_at, wasted
        while queue and free_at <= t:
            at, c = queue.popleft()
            start = max(free_at, at)
            free_at = start + service
            lat = free_at - at
            s = stat(c)
            if lat <= deadline:
                s["ok"] += 1
                s["lat"].append(lat)
                s["log"].append((at, "ok"))
            else:
                s["timeout"] += 1
                s["log"].append((at, "timeout"))
                wasted += 1

    for at, c in sorted(arrivals):
        serve_until(at)
        s = stat(c)
        if mode == "per_client":
            b = buckets.setdefault(c, TokenBucket(client_rate, client_burst, now=at))
            if not b.allow(at):
                s["rejected"] += 1
                s["log"].append((at, "rejected"))
                continue
        if mode != "unbounded" and len(queue) >= queue_limit:
            s["rejected"] += 1
            s["log"].append((at, "rejected"))
            continue
        queue.append((at, c))
    serve_until(float("inf"))
    return {"clients": clients, "wasted": wasted}


def summarize(result, names):
    """names のクライアントをまとめた数と、成功した頼みの p99（秒）。"""
    tot = {"ok": 0, "rejected": 0, "timeout": 0}
    lat = []
    for n in names:
        s = result["clients"].get(n)
        if not s:
            continue
        for k in tot:
            tot[k] += s[k]
        lat += s["lat"]
    lat.sort()
    tot["sent"] = sum(tot.values())
    tot["p99"] = lat[max(0, -(-99 * len(lat) // 100) - 1)] if lat else None
    return tot
