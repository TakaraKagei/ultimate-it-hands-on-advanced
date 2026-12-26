"""A01-DEVOPS-006-H2 の模範解答：ルールをテストし、影の運用（止めずに数える）で、強さを決める。"""

import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("engine_for_rollout", Path(__file__).resolve().parent / "engine.py")
engine = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(engine)


def _item(case, name):
    return {"name": name, "kind": case["kind"], "meta": case.get("meta", {}), "doc": case["doc"]}


def fired(rules, case, name="case"):
    """その入力で出たルールの id（重ならないように、並べかえる）。"""
    return sorted({f["rule"] for f in engine.evaluate(rules, _item(case, name))})


def run_tests(rules, cases):
    """合わなかったテスト [(名前, 足りない id, 余分な id)]。"""
    out = []
    for c in cases:
        got, want = set(fired(rules, c)), set(c["expect"])
        if got != want:
            out.append((c["name"], sorted(want - got), sorted(got - want)))
    return out


def coverage(rules, cases):
    """どのテストでも一度も出ないルールの id（ルールの順）。悪い例のテストがない、ということ。"""
    seen = {r for c in cases for r in fired(rules, c)}
    return [r["id"] for r in rules if r["id"] not in seen]


def shadow(rules, history):
    """過去の PR に当てはめて、止めずに数える。ルールごとに
    {"hits": 出た PR の数, "tp": そのうち tags の問題が本当にあった数, "fp": hits - tp,
     "missed": 問題があったのに出なかった数, "precision": tp/hits（hits が 0 なら None）,
     "recall": tp/(tp+missed)（分母が 0 なら None）}。"""
    stats = {}
    for r in rules:
        tags = set(r.get("tags", []))
        hits = tp = missed = 0
        for h in history:
            on = r["id"] in fired([r], h, f"pr{h['pr']}")
            real = bool(tags & set(h["problems"]))
            hits += on
            tp += on and real
            missed += real and not on
        stats[r["id"]] = {"hits": hits, "tp": tp, "fp": hits - tp, "missed": missed,
                          "precision": round(tp / hits, 3) if hits else None,
                          "recall": round(tp / (tp + missed), 3) if tp + missed else None}
    return stats


def promote(stats, min_hits=5, hard_at=0.95, soft_at=0.8):
    """影の運用の結果から、強さの案 {id: "hard"|"soft"|"advisory"|"keep-shadow"}。
    hits が min_hits より少なければ keep-shadow（まだ決められない）。precision で hard・soft・advisory。"""
    out = {}
    for rid, s in stats.items():
        if s["hits"] < min_hits:
            out[rid] = "keep-shadow"
        elif s["precision"] >= hard_at:
            out[rid] = "hard"
        elif s["precision"] >= soft_at:
            out[rid] = "soft"
        else:
            out[rid] = "advisory"
    return out


def blocked_prs(rules, history):
    """hard のルールで止まる PR の数と、そのうち本当の問題が 1 つもなかった PR の数 (止まる, 無実)。"""
    stop = innocent = 0
    for h in history:
        fs = [f for f in engine.evaluate(rules, _item(h, f"pr{h['pr']}")) if f["level"] == "hard"]
        if fs:
            stop += 1
            tags = {t for r in rules if r["id"] in {f["rule"] for f in fs} for t in r.get("tags", [])}
            innocent += not (tags & set(h["problems"]))
    return stop, innocent
