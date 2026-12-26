"""半分ずつ調べて、最初の悪いコミットを探す（A01-GIT-003-H1 の模範解答）。"""

import subprocess


def bisect_linear(n, test):
    """0 は良い・n-1 は悪いと分かっている一列の履歴で、最初の悪いものを探す。

    test(i) は "good"・"bad"・"skip"。(候補のリスト, 調べた順のリスト) を返す。候補が1つなら決まり。
    """
    lo, hi, tested, skipped = 0, n - 1, [], set()
    while hi - lo > 1:
        mid = (lo + hi) // 2
        order = [mid] + [x for k in range(1, hi - lo) for x in (mid + k, mid - k)]
        pick = next((x for x in order if lo < x < hi and x not in skipped), None)
        if pick is None:                               # あいだが全部「調べられない」
            return sorted(x for x in skipped if lo < x < hi) + [hi], tested
        tested.append(pick)
        r = test(pick)
        if r == "bad":
            hi = pick
        elif r == "good":
            lo = pick
        else:
            skipped.add(pick)
    return [hi], tested


def load_parents(repo):
    """{コミット: [親]}（すべての参照から届くもの）。"""
    out = subprocess.run(["git", "-C", str(repo), "rev-list", "--parents", "--all"],
                         capture_output=True, text=True, check=True).stdout
    return {line.split()[0]: line.split()[1:] for line in out.splitlines()}


def ancestors(parents, c, first_parent=False):
    seen, todo = set(), [c]
    while todo:
        x = todo.pop()
        if x not in seen:
            seen.add(x)
            ps = parents.get(x, [])
            todo += ps[:1] if first_parent else ps
    return seen


def candidates(parents, goods, bad, first_parent=False):
    """bad とその祖先のうち、どの good の祖先でもないもの。"""
    cand = ancestors(parents, bad, first_parent)
    for g in goods:
        cand -= ancestors(parents, g)
    return cand


def midpoint(parents, goods, bad, skip=(), first_parent=False):
    """候補を、いちばん半分に近く分けるコミット（同じなら ID の小さいもの）。なければ None。"""
    cand = candidates(parents, goods, bad, first_parent)
    n, best = len(cand), None
    for c in sorted(cand - set(skip) - {bad}):
        a = len(ancestors(parents, c, first_parent) & cand)
        score = min(a, n - a)
        if best is None or score > best[0]:
            best = (score, c)
    return best[1] if best else None


def bisect_dag(parents, good, bad, test, first_parent=False):
    """枝分かれとマージのある履歴で探す。(最初の悪いコミット か 候補のリスト, 調べた順のリスト)。"""
    goods, skip, tested = [good] if isinstance(good, str) else list(good), set(), []
    while True:
        cand = candidates(parents, goods, bad, first_parent)
        if len(cand) == 1:
            return bad, tested
        c = midpoint(parents, goods, bad, skip, first_parent)
        if c is None:
            return sorted(cand - (cand - skip - {bad}) | {bad}), tested
        tested.append(c)
        r = test(c)
        if r == "bad":
            bad = c
        elif r == "good":
            goods.append(c)
        else:
            skip.add(c)
