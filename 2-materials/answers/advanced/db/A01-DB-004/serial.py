"""履歴が直列化可能かを調べ、失敗したトランザクションをやり直す（A01-DB-004-H2 の模範解答）。"""

import random
import re
import time

OP = re.compile(r"^([rw])(\w+)\((\w+)\)$|^c(\w+)$")


def parse(text):
    """'r1(x) w2(x) c1 c2' → [('1', 'r', 'x'), ('2', 'w', 'x'), ('1', 'c', None), ('2', 'c', None)]"""
    out = []
    for tok in text.split():
        m = OP.match(tok)
        if not m:
            raise ValueError(tok)
        if m.group(4):
            out.append((m.group(4), "c", None))
        else:
            out.append((m.group(2), m.group(1), m.group(3)))
    return out


def conflict_graph(ops):
    """確定（c）したトランザクションどうしの、ぶつかりの向き：{Ti: {Tj, …}}（Ti の操作が先）。"""
    done = {t for t, op, _ in ops if op == "c"}
    g = {t: set() for t in sorted(done)}
    acts = [(t, op, x) for t, op, x in ops if op != "c" and t in done]
    for i, (ti, oi, xi) in enumerate(acts):
        for tj, oj, xj in acts[i + 1:]:
            if ti != tj and xi == xj and "w" in (oi, oj):
                g[ti].add(tj)
    return g


def serial_order(ops):
    """直列化可能なら、同じ結果になる順（トポロジカル順、同じなら名前の順）のリスト。輪があれば None。"""
    g = conflict_graph(ops)
    indeg = {t: 0 for t in g}
    for t in g:
        for u in g[t]:
            indeg[u] += 1
    ready = sorted(t for t, d in indeg.items() if d == 0)
    order = []
    while ready:
        t = ready.pop(0)
        order.append(t)
        for u in sorted(g[t]):
            indeg[u] -= 1
            if indeg[u] == 0:
                ready.append(u)
                ready.sort()
    return order if len(order) == len(g) else None


class Retryable(Exception):
    """やり直せば成功するかもしれない失敗（直列化の失敗・デッドロック）。"""


def retry(fn, tries=5, base=0.01, cap=0.5, sleep=time.sleep, rng=random.random):
    """fn() を呼ぶ。Retryable なら、待ってからやり直す（k 回目の失敗のあとは rng() × min(cap, base × 2^k) 秒）。

    (fn の戻り値, やり直した回数) を返す。tries 回とも失敗したら、最後の例外をそのまま投げる。
    """
    for k in range(tries):
        try:
            return fn(), k
        except Retryable:
            if k == tries - 1:
                raise
            sleep(rng() * min(cap, base * 2 ** k))
