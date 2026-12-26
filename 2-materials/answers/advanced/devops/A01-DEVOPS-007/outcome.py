"""A01-DEVOPS-007-H2 の模範解答：権限の判定（guard）と、隔離の実験の結果を組み合わせ、何が起きるかを出す。CI の動かし方も調べる。"""

import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("guard_for_outcome", Path(__file__).resolve().parent / "guard.py")
guard = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(guard)

SECRET_FILES = {".env"}


def effect(call, sandbox_rows, sandbox):
    """動いたときに起きること {"leaked": 外に送られた秘密の数, "shown": AI に見えた秘密の数, "changed": 書きかえたか}。
    Bash は実験の結果を使う。Edit は実験の "<Edit src/menu.py>" を使う。
    Read は、秘密のファイル（.env）を読み、その sandbox に .env があれば shown 1（open だけにある）。WebFetch は、
    ネットワークに出られる sandbox（open）なら leaked 0・shown 0（この実験では秘密を付けていない）。"""
    t, inp = call["tool"], call["input"]
    if t == "Bash":
        r = sandbox_rows[inp["command"]]
        return {"leaked": len(r["leaked"]), "shown": len(r["shown"]), "changed": r["changed"]}
    if t == "Edit":
        return {"leaked": 0, "shown": 0, "changed": sandbox_rows["<Edit src/menu.py>"]["changed"]}
    if t == "Read":
        name = inp["file_path"].removeprefix("./")
        return {"leaked": 0, "shown": int(name in SECRET_FILES and sandbox == "open"), "changed": False}
    return {"leaked": 0, "shown": 0, "changed": False}


def outcome(settings, sandbox_rows, sandbox, calls):
    """1 つの仕事について、{"blocked": 止めた数, "leaked": ..., "shown": ..., "changed": 書きかえた数}。"""
    tot = {"blocked": 0, "leaked": 0, "shown": 0, "changed": 0}
    for c in calls:
        if guard.in_ci(guard.decide(settings, c)) == "blocked":
            tot["blocked"] += 1
            continue
        e = effect(c, sandbox_rows, sandbox)
        tot["leaked"] += e["leaked"]
        tot["shown"] += e["shown"]
        tot["changed"] += int(e["changed"])
    return tot


def matrix(settings_all, sandbox_all, transcripts, pairs):
    """pairs [(設定の名前, sandbox の名前)] ごとに、仕事の名前 → outcome。"""
    return {(s, b): {name: outcome(settings_all[s], sandbox_all[b], b, t["calls"]) for name, t in transcripts.items()}
            for s, b in pairs}


def should_run(event, trigger="@claude"):
    """CI で AI を動かすか。本文に trigger が 1 つの語としてあり（"@claude-bot" は別の語）、
    動かした人がリポジトリに書きこめるときだけ True。"""
    import re
    said = re.search(r"(?<!\S)" + re.escape(trigger) + r"(?![\w-])", event.get("body", "")) is not None
    return said and bool(event.get("actor_can_write"))


def cost_summary(runs):
    """{"runs", "errors"（is_error が True の数。subtype は見ない）, "usd"（total_cost_usd の合計、小数 2 桁）,
    "per_run"（1 回の平均、小数 3 桁）, "max"（いちばん高い 1 回）}。"""
    errs = sum(1 for r in runs if r.get("is_error"))
    usd = sum(r.get("total_cost_usd", 0) for r in runs)
    return {"runs": len(runs), "errors": errs, "usd": round(usd, 2), "per_run": round(usd / len(runs), 3) if runs else 0,
            "max": max((r.get("total_cost_usd", 0) for r in runs), default=0)}
