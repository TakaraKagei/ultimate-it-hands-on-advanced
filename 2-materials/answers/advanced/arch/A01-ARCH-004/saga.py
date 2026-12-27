"""A01-ARCH-004-H1 模範解答：Saga の進め役（オーケストレーター）。"""


def step(name, action, compensate=None):
    """action(attempt) と compensate(attempt) は、attempt（0 から）を受け取る。"""
    return {"name": name, "action": action, "compensate": compensate}


def _try(fn, tries, retryable):
    last = None
    for attempt in range(tries):
        try:
            return True, fn(attempt), None
        except Exception as e:  # noqa: BLE001
            last = e
            if not retryable(e):
                break
    return False, None, last


def run_saga(steps, retries=3, comp_retries=5, retryable=lambda e: isinstance(e, TimeoutError), log=None):
    """steps を順に進める。retryable な失敗は retries 回まで試す。失敗したら、終わった手順を逆順に取り消す。
    取り消しは comp_retries 回まで試し、それでもだめなら "stuck"（人が直す）。
    log があれば、{"event": start/done/failed/compensate/compensated/comp_failed/end, "step": 名前} を append する。
    戻り値：{"status": "done" | "compensated" | "stuck", "failed": 名前か None, "done": [...], "stuck": [...]}"""
    def rec(event, name=None, **kw):
        if log is not None:
            log.append({"event": event, "step": name, **kw})
    done = []
    for s in steps:
        rec("start", s["name"])
        ok, _, err = _try(s["action"], retries, retryable)
        if ok:
            done.append(s)
            rec("done", s["name"])
            continue
        rec("failed", s["name"], error=type(err).__name__)
        stuck = compensate(done, comp_retries, rec)
        status = "stuck" if stuck else "compensated"
        rec("end", status=status)
        return {"status": status, "failed": s["name"], "done": [d["name"] for d in done], "stuck": stuck}
    rec("end", status="done")
    return {"status": "done", "failed": None, "done": [d["name"] for d in done], "stuck": []}


def compensate(done, comp_retries, rec=lambda *a, **k: None):
    """終わった手順を、逆順に取り消す。取り消せなかった手順の名前を返す。"""
    stuck = []
    for s in reversed(done):
        if s["compensate"] is None:
            continue
        rec("compensate", s["name"])
        ok, _, _ = _try(s["compensate"], comp_retries, lambda e: True)
        rec("compensated" if ok else "comp_failed", s["name"])
        if not ok:
            stuck.append(s["name"])
    return stuck
