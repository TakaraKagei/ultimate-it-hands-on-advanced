"""A01-DATA-006-H1 模範解答：時間の窓に分ける。全部そろってから数える（答え合わせ用）。"""

import json


def load(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def tumbling(t, size):
    """t が入る、重ならない窓の始まり。"""
    return int(t // size) * size


def hopping(t, size, slide):
    """t が入る、重なる窓の始まりのリスト（小さい順）。"""
    last = int(t // slide) * slide
    starts = []
    s = last
    while s > t - size:
        if s >= 0:
            starts.append(s)
        s -= slide
    return sorted(starts)


def sessions(times, gap):
    """時刻のリストを、gap 秒より長く空いたところで切った (始まり, 終わり) のリスト。"""
    out = []
    for t in sorted(times):
        if out and t - out[-1][1] <= gap:
            out[-1][1] = t
        else:
            out.append([t, t])
    return [tuple(s) for s in out]


def dedup(events):
    """同じ event_id は、最初に届いたものだけ残す（届いた順を保つ）。"""
    seen, out = set(), []
    for e in events:
        if e["event_id"] not in seen:
            seen.add(e["event_id"])
            out.append(e)
    return out


def batch_totals(events, size, time_key="event_time"):
    """{窓の始まり: (件数, 金額の合計)}。重複を除いてから、time_key の時刻で窓に分ける。"""
    out = {}
    for e in dedup(events):
        w = tumbling(e[time_key], size)
        c, s = out.get(w, (0, 0))
        out[w] = (c + 1, s + e["amount"])
    return dict(sorted(out.items()))
