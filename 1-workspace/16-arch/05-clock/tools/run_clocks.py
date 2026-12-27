"""2 つの店（A・B）が、同じ在庫のメモを交互に書きかえる。B の時計は 300 ミリ秒遅れている。
書きかえは 50 ミリ秒で相手に届く。壁の時計・ランポート時計・ベクトル時計で、順番の判断を比べる。

    python 16-arch/05-clock/tools/run_clocks.py
"""

import json
import random
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import clocks  # noqa: E402

SKEW = {"A": 0.0, "B": -0.300}
DELAY = 0.050
rnd = random.Random(1605)
t, ups = 0.0, []
for i in range(1000):
    t += rnd.expovariate(1 / 0.25)            # 平均 250 ミリ秒ごと
    ups.append({"i": i, "t": t, "store": rnd.choice("AB")})

lam = {s: clocks.Lamport() for s in "AB"}
vec = {s: clocks.VectorClock(s, "AB") for s in "AB"}
delivered = {s: 0 for s in "AB"}             # 相手から受け取った最後の書きかえの番号 + 1
for u in ups:
    s, other = u["store"], "B" if u["store"] == "A" else "A"
    # 相手の書きかえのうち、届いているもの（50 ミリ秒前までのもの）を受け取る
    for v in ups[delivered[s]:u["i"]]:
        if v["store"] == other and v["t"] + DELAY <= u["t"]:
            lam[s].recv(v["lam"])
            vec[s].recv(v["vec"])
    delivered[s] = max([delivered[s]] + [v["i"] + 1 for v in ups[:u["i"]] if v["store"] == other and v["t"] + DELAY <= u["t"]])
    u["wall"] = u["t"] + SKEW[s]
    u["lam"] = lam[s].send()
    u["vec"] = vec[s].send()

res = {"pairs": 0, "causal": 0, "concurrent": 0, "wall_wrong": 0, "lamport_wrong": 0, "vector_concurrent": 0}
for a, b in zip(ups, ups[1:]):
    if a["store"] == b["store"]:
        continue
    res["pairs"] += 1
    rel = clocks.compare(a["vec"], b["vec"])
    if rel == "before":
        res["causal"] += 1
        res["wall_wrong"] += clocks.lww((a["wall"], a["store"], "a"), (b["wall"], b["store"], "b"))[2] == "a"
        res["lamport_wrong"] += clocks.lww((a["lam"], a["store"], "a"), (b["lam"], b["store"], "b"))[2] == "a"
    elif rel == "concurrent":
        res["concurrent"] += 1
print(f"店が入れかわる、となりあった書きかえ：{res['pairs']} 組")
print(f"  あとの書きかえが前のものを見ていた（因果あり）：{res['causal']} 組")
print(f"     壁の時計で「前のほうが新しい」と判断して、あとの書きかえを捨てる：{res['wall_wrong']} 組")
print(f"     ランポート時計で同じ判断をする：{res['lamport_wrong']} 組")
print(f"  どちらも相手を見ていない（同時）：{res['concurrent']} 組 → ベクトル時計なら「同時」と分かる")
(L / "out").mkdir(exist_ok=True)
(L / "out" / "clocks.json").write_text(json.dumps(res))
