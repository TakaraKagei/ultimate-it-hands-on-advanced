"""A01-ARCH-004-H2 模範解答：Saga の記録をファイルに残し、進め役が落ちても取り消しを終わらせる。"""

import json
from pathlib import Path

from saga import compensate


class SagaLog:
    """1 行 1 件の JSON で、saga ごとの出来事を追記する。append は run_saga の log として使える。"""

    def __init__(self, path, saga_id):
        self.path = Path(path)
        self.saga_id = saga_id

    def append(self, record):
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"saga": self.saga_id, **record}, ensure_ascii=False) + "\n")
            f.flush()


def read(path):
    """{saga_id: [出来事, ...]}（書いた順）。最後の行が途中で切れていたら、その行は捨てる。"""
    out = {}
    p = Path(path)
    if not p.exists():
        return out
    for line in p.read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        out.setdefault(r["saga"], []).append(r)
    return out


def unfinished(path):
    """end の記録がない saga の id（書いた順）。"""
    return [k for k, ev in read(path).items() if not any(e["event"] == "end" for e in ev)]


def recover(path, make_steps, comp_retries=5):
    """終わっていない saga を取り消して終わらせる。始めたが終わったか分からない手順も、取り消しの対象にする
    （だから取り消しは「やっていなければ何もしない」ように作る）。{saga_id: 取り消せなかった手順} を返す。"""
    result = {}
    events = read(path)
    for sid in unfinished(path):
        steps = {s["name"]: s for s in make_steps(sid)}
        touched, already = [], set()
        for e in events[sid]:
            if e["event"] == "start" and e["step"] not in touched:
                touched.append(e["step"])
            if e["event"] == "compensated":
                already.add(e["step"])
        todo = [steps[n] for n in touched if n not in already]
        log = SagaLog(path, sid)
        stuck = compensate(todo, comp_retries, lambda ev, name=None, **kw: log.append({"event": ev, "step": name, **kw}))
        log.append({"event": "end", "step": None, "status": "stuck" if stuck else "compensated", "recovered": True})
        result[sid] = stuck
    return result
