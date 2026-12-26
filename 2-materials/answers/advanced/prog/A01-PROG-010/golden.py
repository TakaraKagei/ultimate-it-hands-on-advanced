"""今の動きを記録して固定するテスト（ゴールデンマスター）の道具。A01-PROG-010-H1 の模範解答。"""

import json
import sys
from dataclasses import dataclass
from pathlib import Path


def _plain(x):
    """JSON にできる形にそろえる（タプルはリスト、知らない型は repr）。"""
    return json.loads(json.dumps(x, ensure_ascii=False, default=repr))


def run_one(func, x, normalize=None):
    try:
        out = func(x)
    except Exception as e:  # noqa: BLE001 どんな例外も「動き」として記録する
        return {"input": x, "output": None, "error": f"{type(e).__name__}: {e}"}
    if normalize:
        out = normalize(out)
    return {"input": x, "output": _plain(out), "error": None}


def record(func, inputs, normalize=None):
    return [run_one(func, x, normalize) for x in inputs]


def save(cases, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(cases, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


@dataclass
class Diff:
    input: object
    expected: dict
    actual: dict


def verify(func, cases, normalize=None):
    """記録した cases と同じ動きをするか。違う入力の Diff のリスト（記録の順）。"""
    out = []
    for c in cases:
        got = run_one(func, c["input"], normalize)
        exp = {"output": c["output"], "error": c["error"]}
        act = {"output": got["output"], "error": got["error"]}
        if exp != act:
            out.append(Diff(c["input"], exp, act))
    return out


def _lines_for(func, x):
    target = func.__code__.co_filename
    hit = set()

    def tracer(frame, event, arg):
        if frame.f_code.co_filename != target:
            return None
        if event == "line":
            hit.add(frame.f_lineno)
        return tracer

    old = sys.gettrace()
    sys.settrace(tracer)
    try:
        func(x)
    except Exception:  # noqa: BLE001
        pass
    finally:
        sys.settrace(old)
    return hit


def line_coverage(func, inputs):
    """inputs で func を動かしたとき、func のファイルの中で動いた行の番号の集合。"""
    hit = set()
    for x in inputs:
        hit |= _lines_for(func, x)
    return hit


def minimize(func, inputs):
    """同じ行のカバレッジを保つ、少ない入力（新しく通る行がいちばん多いものから選ぶ。同じなら先のもの）。"""
    each = [_lines_for(func, x) for x in inputs]
    covered, chosen = set(), []
    while True:
        best, gain = None, 0
        for i, s in enumerate(each):
            g = len(s - covered)
            if g > gain:
                best, gain = i, g
        if best is None:
            return chosen
        chosen.append(inputs[best])
        covered |= each[best]
