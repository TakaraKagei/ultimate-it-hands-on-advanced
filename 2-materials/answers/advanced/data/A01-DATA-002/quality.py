"""A01-DATA-002-H2 模範解答：1 日分の全体を、これまでのデータと比べて確かめる。標準ライブラリだけ。"""

from statistics import median


def to_num(rows):
    """文字の行を、数の行に直す（H1 で確かめ済みの行を渡す）。"""
    return [{"date": r["date"], "store_id": int(r["store_id"]), "category": r["category"],
             "qty": int(r["qty"]), "sales": int(r["sales"])} for r in rows]


def store_totals(rows):
    """{(date, store_id): 売上の合計}"""
    out = {}
    for r in rows:
        k = (r["date"], r["store_id"])
        out[k] = out.get(k, 0) + r["sales"]
    return out


def completeness(batch, stores):
    """届かなかった店舗のリスト（小さい順）。"""
    got = {r["store_id"] for r in batch}
    return sorted(s for s in stores if s not in got)


def partial_stores(batch, n_categories=8):
    """届いたが、品目の行が n_categories より少ない店舗のリスト（行を外したあとに起きる）。"""
    cnt = {}
    for r in batch:
        cnt[r["store_id"]] = cnt.get(r["store_id"], 0) + 1
    return sorted(s for s, n in cnt.items() if n < n_categories)


def unit_price_outliers(batch, history, factor=3.0):
    """sales / qty（1 個の値段）が、その品目のこれまでの中央値の factor 倍より大きいか、1/factor より小さい
    (store_id, category) のリスト。qty が 0 の行は見ない。"""
    med = {}
    for r in history:
        if r["qty"] > 0:
            med.setdefault(r["category"], []).append(r["sales"] / r["qty"])
    med = {c: median(v) for c, v in med.items()}
    out = []
    for r in batch:
        if r["qty"] > 0:
            p = r["sales"] / r["qty"] / med[r["category"]]
            if p > factor or p < 1 / factor:
                out.append((r["store_id"], r["category"]))
    return sorted(set(out))


def volume_outliers(batch, history, factor=3.0):
    """店舗の売上の合計が、その店舗のこれまでの 1 日の中央値の factor 倍より大きいか、1/factor より小さい店舗。"""
    by_store = {}
    for (d, s), v in store_totals(history).items():
        by_store.setdefault(s, []).append(v)
    out = []
    for (d, s), v in store_totals(batch).items():
        m = median(by_store[s])
        if v > m * factor or v < m / factor:
            out.append(s)
    return sorted(out)


def run_checks(batch, history, stores, expected_date):
    """[(検査の名前, 重さ, 中身)]。重さは "error"（止める）か "warn"（知らせる）。問題がなければ入れない。"""
    res = []
    dates = sorted({r["date"] for r in batch})
    if dates != [expected_date]:
        res.append(("freshness", "error", dates))
    miss = completeness(batch, stores)
    if miss:
        res.append(("completeness", "warn" if len(miss) <= 3 else "error", miss))
    part = partial_stores(batch)
    if part:
        res.append(("partial", "warn", part))
    up = unit_price_outliers(batch, history)
    if up:
        res.append(("unit_price", "error", up))
    vo = volume_outliers(batch, history)
    if vo:
        res.append(("volume", "warn", vo))
    return res


def gate(results):
    """"stop"（error がある）・"warn"（warn だけ）・"pass"。"""
    sev = {s for _, s, _ in results}
    return "stop" if "error" in sev else "warn" if "warn" in sev else "pass"


def forecast(history, days=7):
    """店舗ごとの、次の日の売上の予測 {store_id: 直近 days 日の 1 日の平均（整数に丸める）}。"""
    tot = store_totals(history)
    last = sorted({d for d, _ in tot})[-days:]
    out = {}
    for (d, s), v in tot.items():
        if d in last:
            out[s] = out.get(s, 0) + v
    return {s: round(v / len(last)) for s, v in out.items()}
