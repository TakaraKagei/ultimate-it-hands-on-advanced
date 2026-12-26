"""A01-VIRT-005-H1 の模範解答：HPA の台数の決め方を自分で書き、本物の記録と比べ、設定を比べる。

Kubernetes の文書の考え方：
- 望む台数 = ceil(今の台数 × 今の値 / 目標の値)。比が 1.0 に十分近い（既定の許容 0.1 以内）なら変えない
- CPU の使用率は requests に対する割合。requests がなければ、使用率は決まらず、何もしない
- 増やすときは待たない（既定の安定化の窓 0 秒）。既定の増やし方は「15 秒で 100% か 4 台の多いほう」
- 減らすときは、安定化の窓（既定 300 秒）の中の提案のうち、いちばん大きいものを使う
"""

import math


def desired(current, util, target, tolerance=0.1):
    """1 回の計算の提案。util が None（requests がない・値がない）なら None。"""
    if util is None or not current:
        return None
    ratio = util / target
    if abs(ratio - 1.0) <= tolerance:
        return current
    return math.ceil(current * ratio)


def up_limit(current):
    """15 秒で増やせる上限：100% 増と 4 台増の多いほう。"""
    return current + max(current, 4)


def step(current, util, target, lo, hi, history, now, window=300, tolerance=0.1):
    """次の台数。history は [(時刻, 提案)] で、この関数が足していく（window 秒より古いものは捨てる）。
    提案が None なら current のまま。増やすときは up_limit まで。減らすときは window の中の提案の最大。"""
    raw = desired(current, util, target, tolerance)
    if raw is None:
        return current
    raw = min(max(raw, lo), hi)
    history.append((now, raw))
    history[:] = [(t, r) for t, r in history if now - t <= window]
    if raw > current:
        return min(raw, up_limit(current), hi)
    return max(lo, min(current, max(r for _, r in history)))


def replay(rows, target, lo, hi, tolerance=0.1):
    """本物の記録（rows の各行に t・cpu・current・desired）で、各行の (cpu, current) から desired を計算し、
    [(t, 計算した提案, 記録の desired)] を返す（cpu か current がない行は飛ばす）。安定化の窓は考えない。"""
    out = []
    for r in rows:
        if r.get("cpu") is None or not r.get("current"):
            continue
        d = desired(r["current"], r["cpu"], target, tolerance)
        out.append((r["t"], min(max(d, lo), hi), r["desired"]))
    return out


def simulate(demand, request_m, target, lo, hi, window, start=None, dt=15, ready_delay=15, tolerance=0.1):
    """需要（15 秒ごとの、全体で要る CPU のミリコア）から、台数の動きを作る。
    使用率 = 需要 / (動いている台数 × request_m) × 100（%）。新しい Pod は ready_delay 秒たってから動く。
    返り値は [{"t", "util", "replicas", "ready"}]。"""
    cur = start or lo
    pending = []                     # [(動き出す時刻, 台数)]
    ready = cur
    hist, out = [], []
    for i, d in enumerate(demand):
        now = i * dt
        ready += sum(n for t, n in pending if t <= now)
        pending = [(t, n) for t, n in pending if t > now]
        ready = min(ready, cur)
        util = d / (max(ready, 1) * request_m) * 100
        out.append({"t": now, "util": round(util, 1), "replicas": cur, "ready": ready})
        nxt = step(cur, util, target, lo, hi, hist, now, window, tolerance)
        if nxt > cur:
            pending.append((now + ready_delay, nxt - cur))
        elif nxt < cur:
            ready = min(ready, nxt)
        cur = nxt
    return out


def summary(sim, demand, cap_m):
    """{"pod_minutes": 台数 × 時間の合計（分、小数 1 桁）, "overload_steps": 需要が ready × cap_m を超えた回数,
    "max_replicas": 最大の台数}。"""
    pm = sum(s["replicas"] for s in sim) * 15 / 60
    over = sum(1 for s, d in zip(sim, demand) if d > s["ready"] * cap_m)
    return {"pod_minutes": round(pm, 1), "overload_steps": over, "max_replicas": max(s["replicas"] for s in sim)}
