"""A01-ARCH-005-H2 模範解答：3 つの店の在庫を、分断の間にどう売るか（CP と AP）。"""


def reachable(store, t, partition, stores):
    """t 秒に store から話せる店（自分を含む）。partition は (始め, 終わり, 切り離された店の集合) か None。"""
    if partition is None:
        return set(stores)
    start, end, cut = partition
    if not (start <= t < end):
        return set(stores)
    side = set(cut) if store in cut else set(stores) - set(cut)
    return side


def simulate(mode, requests, stock, partition=None, stores=("A", "B", "C")):
    """requests：[(秒, 店), ...]（1 件で 1 個売る）。mode："CP" か "AP"。
    CP：過半数の店に話せるときだけ売る。数は全体で 1 つ。話せなければ "unavailable" で断る。
    AP：自分の知っている残りが 1 以上なら売る。売ったことは、話せる店にだけ伝わる。分断が終わったら全部そろう。
    戻り値：{"sold", "oversold", "unavailable", "sold_out", "by_store": {店: 売った数}}。"""
    if mode not in ("CP", "AP"):
        raise ValueError(f"mode は CP か AP：{mode}")
    stores = list(stores)
    majority = len(stores) // 2 + 1
    out = {"sold": 0, "oversold": 0, "unavailable": 0, "sold_out": 0, "by_store": {s: 0 for s in stores}}
    known = {s: set() for s in stores}       # AP：その店が知っている売れた記録
    healed = partition is None
    for i, (t, store) in enumerate(sorted(requests)):
        if not healed and t >= partition[1]:
            allsales = set().union(*known.values())
            for s in stores:
                known[s] = set(allsales)
            healed = True
        peers = reachable(store, t, partition, stores)
        if mode == "CP":
            if len(peers) < majority:
                out["unavailable"] += 1
                continue
            if out["sold"] >= stock:
                out["sold_out"] += 1
                continue
            out["sold"] += 1
            out["by_store"][store] += 1
        else:
            if stock - len(known[store]) <= 0:
                out["sold_out"] += 1
                continue
            for p in peers:
                known[p].add(i)
            out["sold"] += 1
            out["by_store"][store] += 1
    out["oversold"] = max(0, out["sold"] - stock)
    return out


def write_latency(mode, rtt_ms, local_ms=1.0, majority_rtts=None):
    """分断がないときの 1 回の書きこみの時間（PACELC の E の部分）。
    CP（過半数に届くまで待つ）：自分以外で、過半数に足りない数だけ、近い順に返事を待つ。
    AP（自分だけ書いてすぐ返す）：local_ms。majority_rtts は、ほかの店までの往復の時間の一覧。"""
    if mode == "AP":
        return local_ms
    rtts = sorted(majority_rtts if majority_rtts is not None else [rtt_ms, rtt_ms])
    need = (len(rtts) + 1) // 2 + 1 - 1       # 自分を数えて過半数になるのに要る、ほかの店の数
    return local_ms + (rtts[need - 1] if need > 0 else 0)
