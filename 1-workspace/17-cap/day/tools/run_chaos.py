"""決済のサービスを壊して、注文がどうなるかを試す（時間は計算の中だけで進める。1 回 1 秒ほどで終わる）。

1. 決済が 3 秒間落ちる（すぐ失敗を返す）。戻ったあとも、1 秒に 200 回より多く呼ばれると、さばききれず失敗する
2. 決済が 3 秒間遅くなる（1 回 2 秒）
3. outbox を送る係が、送ったあと印を付ける前に落ちる・送るのに失敗する

AI の案：タイムアウト 10 秒・失敗したらすぐ 3 回送り直す・ブレーカーなし・送る前に印を付ける
自分の案：タイムアウト 0.3 秒・app/resilience.py の backoff と CircuitBreaker・app/relay.py

    python 17-cap/day/tools/run_chaos.py
"""

import heapq
import json
import random
import sys
import tempfile
from collections import deque
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
sys.path.insert(0, str(L / "tools"))
from app.relay import Inbox, relay_once  # noqa: E402
from app.resilience import CircuitBreaker, backoff  # noqa: E402
from app.store import Store  # noqa: E402

RATE, END, OUT0, OUT1, CAPACITY = 60, 15.0, 3.0, 6.0, 200
POLICIES = {
    "AI の案": {"timeout": 10.0, "retries": 3, "backoff": False, "breaker": False},
    "自分の案": {"timeout": 0.3, "retries": 2, "backoff": True, "breaker": True},
}


def simulate(policy, mode, seed=1):
    rng = random.Random(seed)
    now = [0.0]
    br = CircuitBreaker(threshold=10, cooldown=1.0, clock=lambda: now[0]) if policy["breaker"] else None
    ev, seq = [], [0]
    calls, recent = [], deque()
    inflight, peak = [0], [0]
    done = []                          # (最初に押した時刻, 結果, 終わった時刻)

    def push(t, *a):
        seq[0] += 1
        heapq.heappush(ev, (t, seq[0], a))

    t, i = 0.0, 0
    while t < END:
        push(t, "tap", {"first": t, "taps": 0})
        i += 1
        t = i / RATE

    def payment(t):
        """結果（成功か）と、かかる秒。"""
        while recent and recent[0] <= t - 1.0:
            recent.popleft()
        recent.append(t)
        calls.append(t)
        if OUT0 <= t < OUT1:
            return (False, 0.005) if mode == "down" else (True, 2.0)
        if mode == "down" and len(recent) > CAPACITY:
            return False, 0.005
        return True, 0.015

    while ev:
        t, _, (kind, *rest) = heapq.heappop(ev)
        now[0] = t
        if kind == "tap":
            o = rest[0]
            o["taps"] += 1
            inflight[0] += 1
            peak[0] = max(peak[0], inflight[0])
            push(t, "call", o, 0)
        elif kind == "call":
            o, attempt = rest
            if br and not br.allow():
                push(t + 0.001, "fail", o, attempt, "open")
                continue
            ok, dur = payment(t)
            if dur > policy["timeout"]:
                push(t + policy["timeout"], "fail", o, attempt, "timeout")
            elif ok:
                push(t + dur, "ok", o)
            else:
                push(t + dur, "fail", o, attempt, "error")
        elif kind == "ok":
            o = rest[0]
            if br:
                br.success()
            inflight[0] -= 1
            done.append((o["first"], "ok", t))
        elif kind == "fail":
            o, attempt, why = rest
            if br and why != "open":
                br.failure()
            if why != "open" and attempt < policy["retries"]:
                wait = backoff(attempt, 0.1, 1.0, rng.random) if policy["backoff"] else 0.0
                push(t + wait, "call", o, attempt + 1)
                continue
            inflight[0] -= 1
            if o["taps"] < 3:                       # アプリは 1 秒後に、同じキーでもう一度送る（最大 3 回）
                push(t + 1.0, "tap", o)
            else:
                done.append((o["first"], "gave_up", t))

    ok = sorted(e - f for f, r, e in done if r == "ok")
    per_s = {}
    for c in calls:
        per_s[int(c)] = per_s.get(int(c), 0) + 1
    okrate = {}
    for f, r, e in done:
        k = int(f)
        a, b = okrate.get(k, (0, 0))
        okrate[k] = (a + (r == "ok"), b + 1)
    recovered = next((s for s in range(int(OUT1), int(END) + 5)
                      if s in okrate and okrate[s][0] / okrate[s][1] >= 0.95), None)
    return {"orders": len(done), "ok": len(ok), "gave_up": sum(r == "gave_up" for _, r, _ in done),
            "payment_calls": len(calls), "peak_inflight": peak[0],
            "p99_ms": round(ok[max(0, -(-99 * len(ok) // 100) - 1)] * 1000, 1) if ok else None,
            "recovered_at": recovered,
            "calls_per_s": [per_s.get(s, 0) for s in range(int(END) + 5)],
            "ok_share": [round(okrate[s][0] / okrate[s][1], 3) if s in okrate else None for s in range(int(END))]}


def ai_relay_once(store, publish, limit=100):
    """AI の案：先に印を付けてから送る（送るのに失敗すると、そのイベントは二度と送られない）。"""
    sent = 0
    for e in store.pending_events(limit):
        store.mark_sent([e["id"]])
        try:
            publish(e)
            sent += 1
        except Exception:
            break
    return sent


class NaiveInbox:
    """AI の案の受け手：届いた回数だけポイントを足す。"""

    def __init__(self):
        self.points = 0

    def handle(self, e):
        self.points += e["payload"]["qty"]
        return True


class Crash(Exception):
    pass


def relay_chaos(relay, inbox_cls, seed=7):
    rng = random.Random(seed)
    with tempfile.TemporaryDirectory() as d:
        st = Store(Path(d) / "day.db")
        st.seed("limited-blend", 10_000)
        for i in range(500):
            st.place_order(f"member-{i % 300:04d}", f"key-{i:06d}", "limited-blend", 1 + i % 3)
        expected = sum(1 + i % 3 for i in range(500))
        inbox = inbox_cls(Path(d) / "inbox.db") if inbox_cls is Inbox else inbox_cls()
        stats = {"publish_fail": 0, "crash_after_publish": 0, "rounds": 0}

        def publish(e):
            r = rng.random()
            if r < 0.2:
                stats["publish_fail"] += 1
                raise ConnectionError("ポイントのサービスにつながらない")
            inbox.handle(e)
            if r < 0.3:
                stats["crash_after_publish"] += 1
                raise Crash()            # 送れたが、印を付ける前に送る係が落ちた
        while stats["rounds"] < 2000:
            stats["rounds"] += 1
            try:
                if relay(st, publish) == 0 and not st.pending_events(1):
                    break
            except Crash:
                pass
        got = inbox.total() if isinstance(inbox, Inbox) else inbox.points
        return {"expected": expected, "points": got, "pending": len(st.pending_events(1000)), **stats}


out = {}
for mode, title in (("down", "1. 決済が 3 秒落ちる（戻ったあと、1 秒 200 回を超えるとさばけない）"),
                    ("slow", "2. 決済が 3 秒間、1 回 2 秒かかる")):
    print(f"== {title}")
    out[mode] = {}
    for name, pol in POLICIES.items():
        r = simulate(pol, mode)
        out[mode][name] = r
        rec = f"{r['recovered_at']} 秒" if r["recovered_at"] is not None else "15 秒までに戻らない"
        print(f"  {name:<6} 注文 {r['orders']}・成功 {r['ok']}・あきらめ {r['gave_up']}・決済を呼んだ数 {r['payment_calls']}・"
              f"同時に待つ注文 最大 {r['peak_inflight']}・成功の p99 {r['p99_ms']} ms・95% 以上に戻った {rec}")

print("== 3. outbox を送る係が落ちる（送るのに失敗 2 割・送ったあと印を付ける前に落ちる 1 割）")
out["relay"] = {}
for name, relay, inbox in (("AI の案（先に印・数えるだけ）", ai_relay_once, NaiveInbox),
                           ("送ってから印・数えるだけ", relay_once, NaiveInbox),
                           ("自分の案（送ってから印・Inbox）", relay_once, Inbox)):
    r = relay_chaos(relay, inbox)
    out["relay"][name] = r
    print(f"  {name:<20} 付くはずのポイント {r['expected']}・付いたポイント {r['points']}（差 {r['points'] - r['expected']:+}）")
(L / "out").mkdir(exist_ok=True)
(L / "out" / "chaos.json").write_text(json.dumps(out, ensure_ascii=False))
