"""A01-ARCH-009-H1 模範解答：設計の案を、要件で絞り、重みで比べ、重みの変化に強いか確かめる。"""


def availability(spec):
    """数・{"series": [...]}（全部動いて動く）・{"parallel": [...]}（どれか 1 つ動けば動く）の可用性。"""
    if isinstance(spec, (int, float)):
        return float(spec)
    if "series" in spec:
        a = 1.0
        for s in spec["series"]:
            a *= availability(s)
        return a
    if "parallel" in spec:
        down = 1.0
        for s in spec["parallel"]:
            down *= 1 - availability(s)
        return 1 - down
    raise ValueError(f"series か parallel を使ってください：{spec}")


def check(option, nfr):
    """満たさない要件の名前の一覧（満たせば空）。"""
    bad = []
    if availability(option["availability"]) < nfr["availability"]:
        bad.append("可用性")
    if option["max_rps"] < nfr["peak_rps"] * nfr.get("headroom", 1.0):
        bad.append("処理できる数")
    if option["p99_ms"] > nfr["p99_ms"]:
        bad.append("p99")
    if option["oversell"] and not nfr["oversell"]:
        bad.append("売りすぎ")
    if option["monthly_cost"] > nfr["monthly_cost_max"]:
        bad.append("費用")
    return bad


def score(options, weights):
    """重み付きの点（重みは合計で割ってそろえる）。点の大きい順に [(名前, 点), ...]。"""
    total = sum(weights.values())
    res = [(name, sum(o["scores"][c] * w for c, w in weights.items()) / total) for name, o in options.items()]
    return sorted(res, key=lambda x: (-x[1], x[0]))


def decide(options, nfr, weights):
    """要件を満たす案だけを比べる。戻り値：(選んだ案, 点の順位, 落ちた案 {名前: 理由})。"""
    rejected = {n: check(o, nfr) for n, o in options.items()}
    rejected = {n: r for n, r in rejected.items() if r}
    ok = {n: o for n, o in options.items() if n not in rejected}
    ranking = score(ok, weights)
    return (ranking[0][0] if ranking else None), ranking, rejected


def flip_weight(a, b, weights, criterion):
    """criterion の重みを w にし、ほかの重みは比を保って残りを分けたとき、a と b の点が同じになる w（0〜1）。なければ None。"""
    total = sum(weights.values())
    rest = {c: w / total for c, w in weights.items() if c != criterion}
    rs = sum(rest.values())
    ra = sum(a["scores"][c] * w for c, w in rest.items()) / rs
    rb = sum(b["scores"][c] * w for c, w in rest.items()) / rs
    d_rest = ra - rb
    d_c = a["scores"][criterion] - b["scores"][criterion]
    den = d_rest - d_c
    if den == 0:
        return None
    w = d_rest / den
    return w if 0 <= w <= 1 else None
