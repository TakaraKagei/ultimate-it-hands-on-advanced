"""A01-ARCH-002-H2 模範解答：書きこみとキャッシュの順番を全部試して、古い値が残る並び方を数える。

登場人物（どれも小さな手順の列）：
  読む人 R：R1 キャッシュを見る（なければ次へ）→ R2 DB を読む → R3 読んだ値をキャッシュに入れる
  書く人 W：W1 DB を v2 にする → W2 キャッシュを直す（やり方で中身が変わる）
  書く人 X：X1 DB を v3 にする → X2 キャッシュを直す（W と同時に書く、もう 1 人）
"""

WRITERS = {"W": "v2", "X": "v3"}


def interleavings(a, b):
    """a と b の、それぞれの順番を保った混ぜ方を全部返す。"""
    if not a:
        return [list(b)]
    if not b:
        return [list(a)]
    return [[a[0]] + r for r in interleavings(a[1:], b)] + [[b[0]] + r for r in interleavings(a, b[1:])]


def run(schedule, strategy, start=("v1", 1)):
    """schedule：["R1", "W1", ...]。strategy：
    "set"：W2 で、自分が書いた値をキャッシュに入れる
    "delete"：W2 でキャッシュを消す
    "versioned"："set" と同じだが、キャッシュの版より新しいときだけ入れる（R3 も同じ）
    戻り値：{"db": 値, "cache": 値か None}。最初、キャッシュは空。"""
    db = {"value": start[0], "ver": start[1]}
    cache = None             # (値, 版)
    read = None
    wrote = {}

    def put(item):
        nonlocal cache
        if strategy != "versioned" or cache is None or item[1] > cache[1]:
            cache = item
    for step in schedule:
        who, n = step[0], step[1:]
        if step == "R1":
            if cache is not None:
                read = "hit"
        elif step == "R2":
            if read != "hit":
                read = (db["value"], db["ver"])
        elif step == "R3":
            if read not in (None, "hit"):
                put(read)
        elif who in WRITERS and n == "1":
            db = {"value": WRITERS[who], "ver": db["ver"] + 1}
            wrote[who] = (db["value"], db["ver"])
        elif who in WRITERS and n == "2":
            if strategy == "delete":
                cache = None
            else:
                put(wrote[who])
        else:
            raise ValueError(f"知らない手順：{step}")
    return {"db": db["value"], "cache": None if cache is None else cache[0]}


def stale_cases(strategy, reader=("R1", "R2", "R3"), writer=("W1", "W2")):
    """reader と writer に、ほかの人の手順を渡してもよい（例：("W1", "W2") と ("X1", "X2")）。
    全部の混ぜ方のうち、終わったときにキャッシュが DB と違う（古い値が残る）並び方。"""
    out = []
    for s in interleavings(list(reader), list(writer)):
        r = run(s, strategy)
        if r["cache"] is not None and r["cache"] != r["db"]:
            out.append(s)
    return out


def lost_on_failover(write_times, lag, fail_at):
    """主のサーバーが fail_at 秒に落ち、複製を主に上げる。複製は lag 秒遅れで書きこみを受け取る（非同期）。
    「書けました」と返したのに失われる書きこみの時刻を返す。"""
    return [t for t in write_times if t <= fail_at and t + lag > fail_at]
