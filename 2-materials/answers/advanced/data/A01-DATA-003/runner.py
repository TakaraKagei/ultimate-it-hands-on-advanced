"""A01-DATA-003-H2 模範解答：仕事を順に動かし、失敗・やり直し・続きからを扱う。"""

import json
import os
from pathlib import Path

from dag import downstream, toposort


def run_day(day, deps, run_task, trigger=None, state=None, retries=2, retry_on=(Exception,), no_retry=(), clear=()):
    """1 日分を動かして、状態 {仕事: {"status", "attempts", "result" または "error"}} を返す。
    - state があれば続きから。success でない仕事と、その後ろの仕事すべてを、もう一度動かす。
      clear に名前を挙げた仕事（入力が送り直された、など）と、その後ろも、もう一度動かす。
      それ以外の success の仕事は、動かさずに結果を使う
    - 前の仕事の status で決める。trigger が all_success（初期）なら全部 success のときだけ動かし、
      そうでなければ "upstream_failed"。all_done なら、前の仕事が何であれ動かす
    - retry_on の例外なら、retries 回までやり直す。no_retry の例外は、やり直さずに "failed"
    """
    trigger = trigger or {}
    state = {k: dict(v) for k, v in (state or {}).items()}
    again = set()
    for t, v in state.items():
        if v["status"] != "success" or t in clear:
            again |= {t, *downstream(deps, t)}
    for t in again:
        if t in state:
            state[t]["status"] = "cleared"
    for t in toposort(deps):
        old = state.get(t, {})
        if old.get("status") == "success":
            continue
        ups = [state[p]["status"] for p in deps[t]]
        if trigger.get(t, "all_success") == "all_success" and any(s != "success" for s in ups):
            state[t] = {"status": "upstream_failed", "attempts": old.get("attempts", 0)}
            continue
        attempts = old.get("attempts", 0)
        for k in range(retries + 1):
            attempts += 1
            try:
                res = run_task(t, day, {p: state[p].get("result") for p in deps[t]})
                state[t] = {"status": "success", "attempts": attempts, "result": res}
                break
            except no_retry as e:
                state[t] = {"status": "failed", "attempts": attempts, "error": f"{type(e).__name__}: {e}"}
                break
            except retry_on as e:
                state[t] = {"status": "failed", "attempts": attempts, "error": f"{type(e).__name__}: {e}"}
    return state


def minutes_spent(state, minutes, before=None):
    """この回に動いた分の合計：(attempts − before の attempts) × その仕事の分。"""
    before = before or {}
    return sum((v["attempts"] - before.get(t, {}).get("attempts", 0)) * minutes[t] for t, v in state.items())


def save_json(path, obj):
    """途中で止まっても壊れないように、一時ファイルに書いてから置きかえる。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def load_json(path, default=None):
    path = Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def write_partition(root, day, record):
    """その日の分を root/date=<日付>.json に、上書きで書く（何回動かしても 1 つ）。書いたパスを返す。"""
    p = Path(root) / f"date={day}.json"
    save_json(p, record)
    return p


def summary(state):
    """{status: 件数}（status の名前の順）"""
    out = {}
    for v in state.values():
        out[v["status"]] = out.get(v["status"], 0) + 1
    return dict(sorted(out.items()))
