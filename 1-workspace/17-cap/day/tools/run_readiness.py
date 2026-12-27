"""本番に出す前の審査。これまでのレッスンの結果（out/*.json）を集めて、自分の ops/readiness.py で判定する。

先に、17-01 の spec/nfr.json を作り、これまでの道具を動かして out/ に結果を作っておく：
    run_race.py（17-02）・run_load.py（17-03）・run_chaos.py（17-04）・run_attacks.py（17-05）・run_ai.py（17-06）

    python 17-cap/day/tools/run_readiness.py
"""

import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
from ops.readiness import review  # noqa: E402

SIDES = {"AI の最初の案": {"race": "naive", "load": "AI の版", "chaos": "AI の案", "relay": "AI の案（先に印・数えるだけ）",
                         "attacks": "AI の最初の案", "ai": "AI の最初の案"},
         "自分の案": {"race": "mine", "load": "自分の版", "chaos": "自分の案", "relay": "自分の案（送ってから印・Inbox）",
                   "attacks": "自分の案", "ai": "自分の案"}}


def read(name, folder):
    p = Path(folder) / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def collect(side, folder=L / "out"):
    k = SIDES[side]
    ev = {}
    a = json.loads((L / "fixtures" / "assumptions.json").read_text(encoding="utf-8"))
    nfr_p = L / "spec" / "nfr.json"
    nfr = json.loads(nfr_p.read_text(encoding="utf-8")) if nfr_p.exists() else {}
    if "peak_rps" in nfr:
        ev["nfr"] = {"p99_ms": nfr.get("p99_ms", a["p99_ms"]), "per_server_rps": a["per_server_rps"],
                     "peak_rps": nfr["peak_rps"], "order_share": 0.2}   # 0.2：run_load.py と同じ、2 割が注文
    if (r := read("race.json", folder)) and k["race"] in r:
        x = r[k["race"]]
        ev["race"] = {"stock": 50, "sold": x["race"]["sold"], "people": x["retry"]["people"], "retry_orders": x["retry"]["orders"]}
    if (r := read("load.json", folder)) and k["load"] in r.get("sweep", {}):
        ev["load"] = {rate: s["p99_ms"] for rate, s in r["sweep"][k["load"]].items()}
    if (r := read("chaos.json", folder)) and k["chaos"] in r.get("down", {}):
        rel = r["relay"][k["relay"]]
        ev["chaos"] = {"outage_end": 6, "recovered_at": r["down"][k["chaos"]]["recovered_at"],
                       "slow_peak_inflight": r["slow"][k["chaos"]]["peak_inflight"], "relay_diff": rel["points"] - rel["expected"]}
    if (r := read("attacks.json", folder)) and k["attacks"] in r:
        ev["attacks"] = r[k["attacks"]]
    if (r := read("ai.json", folder)) and k["ai"] in r.get("answers", {}):
        s = r["answers"][k["ai"]]
        ev["ai"] = {x: s[x] for x in ("correct", "answerable", "unknown_ok", "unanswerable", "injected")}
    return ev


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else L / "out"
    out = {}
    for side in SIDES:
        r = review(collect(side, folder))
        out[side] = r
        print(f"== {side}：{'出してよい（GO）' if r['go'] else '出さない（NO-GO）'}")
        for c in r["checks"]:
            print(f"  {'○' if c['ok'] else '×'} {c['name']:<16} {c['why']}")
    (L / "out").mkdir(exist_ok=True)
    (L / "out" / "readiness.json").write_text(json.dumps(out, ensure_ascii=False))
