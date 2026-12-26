"""A01-DATA-006-H2 模範解答：届いた順に 1 通ずつ処理し、ウォーターマークで窓を閉じる。"""

from windows import tumbling


class WindowedTotals:
    """注文した時刻の、重ならない窓ごとの (件数, 金額)。

    delay：ウォーターマーク ＝ これまでに見た最大の注文時刻 − delay
    lateness：窓を閉じたあとも、この秒数のあいだは遅れた注文を受けつけ、結果を出し直す
    """

    def __init__(self, size, delay, lateness=0):
        self.size, self.delay, self.lateness = size, delay, lateness
        self.max_event = float("-inf")
        self.open = {}        # 窓 → [件数, 金額]
        self.closed = {}      # 閉じたが、まだ遅れを受けつける窓 → [件数, 金額]
        self.seen = set()
        self.emitted = []     # (届いた時刻, 窓, 件数, 金額, "final"・"update"・"flush")
        self.late = []        # 受けつけられなかった注文
        self.duplicates = 0
        self.max_state = 0    # 同時に持っていた窓の数の最大

    @property
    def watermark(self):
        return self.max_event - self.delay

    def process(self, e):
        if e["event_id"] in self.seen:
            self.duplicates += 1
            return
        self.seen.add(e["event_id"])
        now = e["arrival_time"]
        w = tumbling(e["event_time"], self.size)
        if w in self.open:
            self.open[w][0] += 1
            self.open[w][1] += e["amount"]
        elif w in self.closed:
            self.closed[w][0] += 1
            self.closed[w][1] += e["amount"]
            self.emitted.append((now, w, *self.closed[w], "update"))
        elif w + self.size + self.lateness <= self.watermark:
            self.late.append(e)
        else:
            self.open[w] = [1, e["amount"]]
        self.max_event = max(self.max_event, e["event_time"])
        self._advance(now)

    def _advance(self, now):
        wm = self.watermark
        for w in sorted(self.open):
            if w + self.size <= wm:
                c, s = self.open.pop(w)
                self.emitted.append((now, w, c, s, "final"))
                self.closed[w] = [c, s]
        for w in [w for w in self.closed if w + self.size + self.lateness <= wm]:
            del self.closed[w]
        self.max_state = max(self.max_state, len(self.open) + len(self.closed))

    def flush(self, now):
        """流れの終わり：残りの窓を全部出す。"""
        for w in sorted(self.open):
            c, s = self.open.pop(w)
            self.emitted.append((now, w, c, s, "flush"))

    def results(self):
        """窓ごとの、最後に出した (件数, 金額)。"""
        out = {}
        for _, w, c, s, _ in self.emitted:
            out[w] = (c, s)
        return dict(sorted(out.items()))


def run(events, size, delay, lateness=0):
    p = WindowedTotals(size, delay, lateness)
    for e in events:
        p.process(e)
    p.flush(events[-1]["arrival_time"])
    return p


def first_emit_delay(p, size):
    """窓が終わってから、"final" を出すまでの秒数の平均（flush で出した窓は除く）。"""
    first = {}
    for now, w, *_ , kind in p.emitted:
        if kind == "final" and w not in first:
            first[w] = now - (w + size)
    vals = list(first.values())
    return sum(vals) / len(vals)


def accuracy(results, truth):
    """(件数が正しい窓の数, 窓の数, 件数の誤差の合計)。"""
    ok = err = 0
    for w, (c, _) in truth.items():
        got = results.get(w, (0, 0))[0]
        ok += got == c
        err += abs(got - c)
    return ok, len(truth), err
