"""先頭の詰まり（HOL）のシミュレーション（A01-NET-004-H2 の模範解答）。

1本の順番どおりの流れ（TCP の上の HTTP/2）と、ストリームごとに独立した流れ（QUIC の上の HTTP/3）をくらべる。
"""


def schedule(n_streams, pkts, order="rr"):
    """送る順番：パケットごとのストリーム番号のリスト。rr は順番に混ぜる、fifo は1つずつ。"""
    if n_streams <= 0 or pkts <= 0:
        raise ValueError("ストリームとパケットの数は1以上")
    if order == "rr":
        return [s for _ in range(pkts) for s in range(n_streams)]
    if order == "fifo":
        return [s for s in range(n_streams) for _ in range(pkts)]
    raise ValueError(f"order は rr か fifo：{order}")


def arrivals(sched, lost=(), gap=0.001, owd=0.05, rtt=0.1):
    """k 番目のパケットは k×gap に送り、owd 後に着く。lost に入っていれば、さらに rtt 遅れて着く（送り直し）。"""
    lost = set(lost)
    return [k * gap + owd + (rtt if k in lost else 0) for k in range(len(sched))]


def complete(sched, arr, mode="tcp"):
    """ストリームごとの、そろった時刻。tcp は全体で順番どおり、quic はストリームの中だけ順番どおり。"""
    if mode not in ("tcp", "quic"):
        raise ValueError(f"mode は tcp か quic：{mode}")
    n = max(sched) + 1
    done = [0.0] * n
    whole = 0.0
    each = [0.0] * n
    for s, t in zip(sched, arr):
        if mode == "tcp":
            whole = max(whole, t)              # 前のパケットが全部そろうまで、アプリに渡せない
            done[s] = whole
        else:
            each[s] = max(each[s], t)          # 同じストリームの前のパケットだけを待つ
            done[s] = each[s]
    return done


def held(sched, arr, mode="tcp"):
    """着いたのに、前のパケットを待たされたパケットの数（先頭の詰まりで止まった数）。"""
    if mode not in ("tcp", "quic"):
        raise ValueError(f"mode は tcp か quic：{mode}")
    n, whole, each = 0, 0.0, {}
    for s, t in zip(sched, arr):
        before = whole if mode == "tcp" else each.get(s, 0.0)
        if before > t:
            n += 1
        whole = max(whole, t)
        each[s] = max(each.get(s, 0.0), t)
    return n


def compare(n_streams, pkts, lost, order="rr", **kw):
    """損失なし・tcp・quic の完了時刻と、損失で遅れたストリームの数・待たされたパケットの数。"""
    sched = schedule(n_streams, pkts, order)
    base = complete(sched, arrivals(sched, (), **kw), "tcp")
    arr = arrivals(sched, lost, **kw)
    out = {"base": base, "tcp": complete(sched, arr, "tcp"), "quic": complete(sched, arr, "quic")}
    for m in ("tcp", "quic"):
        out[f"{m}_blocked"] = sum(1 for a, b in zip(out[m], base) if a > b + 1e-9)
        out[f"{m}_held"] = held(sched, arr, m)
    return out
