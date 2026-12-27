"""自分の vote.py・replicate.py で Raft を動かす。
1. 選挙の待ち時間をそろえる・ばらばらにする、でリーダーが決まるまでの時間を比べる（200 回）
2. リーダーを止めたら、次のリーダーが決まるまでの時間（200 回）
3. 分断と停止をでたらめに起こしても、安全が守られるか（100 回）。投票のログの確かめを外すと？

    python 16-arch/06-raft/tools/run_raft.py
"""

import json
import random
import sys
import types
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
sys.path.insert(0, str(L / "tools"))
import replicate  # noqa: E402
import vote  # noqa: E402
from raft_sim import Sim  # noqa: E402


def pct(v, p):
    s = sorted(v)
    return s[max(1, -(-p * len(s) // 100)) - 1]


out = {}
print("== 1. はじめのリーダーが決まるまで（5 台・200 回）")
for name, timeout in (("全員 150 ms", (150, 150)), ("150〜300 ms でばらばら", (150, 300))):
    times, elections = [], []
    for seed in range(200):
        s = Sim(vote, rep=replicate, seed=seed, timeout=timeout).run(3000)
        times.append(s.first_leader_at if s.first_leader_at is not None else 3000)
        elections.append(s.stats["elections"])
    none = sum(1 for t in times if t >= 3000)
    out[name] = {"times": times, "elections": elections, "none": none}
    print(f"  {name:<20} p50 {pct(times, 50):6.0f} ms・p99 {pct(times, 99):6.0f} ms・選挙の回数 p50 {pct(elections, 50)}・"
          f"3 秒で決まらない {none} 回")

print("\n== 2. リーダーを 1 秒目に止めたら（200 回）")
gaps, lost = [], 0
for seed in range(200):
    s = Sim(vote, replicate, seed=seed)
    s.run(1000, client_every=20)
    old = s.leader()
    s.crash(old.id)
    t0 = s.now
    while s.now < 4000:
        s.run(s.now + 1, client_every=None)
        ld = s.leader()
        if ld is not None and ld.id != old.id:
            break
    gaps.append(s.now - t0)
    s.run(s.now + 500, client_every=20)
    lost += s.violations["commit"]
out["failover"] = gaps
print(f"  次のリーダーまで p50 {pct(gaps, 50):.0f} ms・p99 {pct(gaps, 99):.0f} ms・確定したのに消えた項目 {lost}")


def chaos(vote_mod, seed):
    rnd = random.Random(seed)
    s = Sim(vote_mod, replicate, seed=seed)
    ev = []
    t = 300
    while t < 6000:
        kind = rnd.choice(["crash", "cut"])
        nid = rnd.choice(s.ids)
        if kind == "crash":
            ev.append((t, lambda s, n=nid: s.crash(n)))
            ev.append((t + rnd.uniform(200, 800), lambda s, n=nid: s.restart(n)))
        else:
            group = set(rnd.sample(s.ids, 2))
            ev.append((t, lambda s, g=group: setattr(s, "cut", g)))
            ev.append((t + rnd.uniform(200, 800), lambda s: setattr(s, "cut", set())))
        t += rnd.uniform(300, 900)
    s.run(7000, client_every=15, events=ev)
    return s


broken = types.SimpleNamespace(**{k: getattr(vote, k) for k in ("majority", "election_timeout")})


def careless(me, req):
    """ログの確かめをしないで投票する（まちがい）。"""
    term, voted = me["term"], me["voted_for"]
    if req["term"] < term:
        return False, term, voted
    if req["term"] > term:
        term, voted = req["term"], None
    if voted in (None, req["candidate"]):
        return True, term, req["candidate"]
    return False, term, voted


broken.on_request_vote = careless
print("\n== 3. 分断と停止をでたらめに起こす（100 回・各 7 秒）")
out["chaos"] = {}
for name, mod in (("正しい投票", vote), ("ログを確かめない投票", broken)):
    el = cm = runs_bad = committed = 0
    for seed in range(100):
        s = chaos(mod, seed)
        el += s.violations["election"]
        cm += s.violations["commit"]
        runs_bad += s.violations["commit"] > 0
        committed += len(s.truth)
    out["chaos"][name] = {"election": el, "commit": cm, "runs_bad": runs_bad, "committed": committed}
    print(f"  {name:<12} 選挙の安全の違反 {el}・確定したのに変わった項目 {cm}（{runs_bad}/100 回）・確定した項目 合計 {committed}")
(L / "out").mkdir(exist_ok=True)
(L / "out" / "raft.json").write_text(json.dumps(out, ensure_ascii=False))
