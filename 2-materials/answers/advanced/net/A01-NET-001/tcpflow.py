"""TCP の接続ごとにまとめ、再送と握手の時間を調べる（A01-NET-001-H2 の模範解答）。"""


def conn_key(p):
    """パケットの向きによらず、同じ接続なら同じになるキー。"""
    a = (p["src"], p["sport"])
    b = (p["dst"], p["dport"])
    return (a, b) if a <= b else (b, a)


def group(packets):
    """{(接続のキー, 何回目か): その接続のパケットのリスト（届いた順）}

    同じポートの組が、あとで別の接続に使われることがある。新しい seq の SYN が来たら、別の接続として数える。
    """
    out = {}
    current = {}            # 接続のキー → (何回目か, 最初の SYN の seq)
    for p in packets:
        k = conn_key(p)
        n, isn = current.get(k, (0, None))
        if p["flags"] == "S" and p["seq"] != isn:
            n, isn = n + 1, p["seq"]
            current[k] = (n, isn)
        elif k not in current:
            current[k] = (n, isn)
        out.setdefault((k, n), []).append(p)
    return out


def analyze(packets, server_port):
    """接続ごとの辞書のリストを、始まった順に返す。

    client_port・start・duration_ms（最初から最後のパケットまで）・
    syn（クライアントが送った SYN の数。2以上なら SYN を送り直した）・
    handshake_ms（最初の SYN から SYN-ACK が来るまで。来なければ None）・
    retrans（中身のあるパケットで、seq が「次に来るはずの位置」より前だった数。送り直しや、順番の入れかわり）・
    dup_acks（クライアントが、同じ ack の番号の ACK をくり返し送った数）・
    bytes（サーバーからクライアントへの中身の合計。同じ seq の送り直しは1回だけ数える）・
    wait_ms（クライアントの最初の中身から、サーバーの最初の中身が届くまで。どちらかがなければ None）・
    max_gap_ms（となり合うパケットの間の、いちばん長い時間。タイムアウトを待つと長くなる）
    """
    result = []
    for pkts in group(packets).values():
        client = [p for p in pkts if p["dport"] == server_port]
        if not client:
            continue
        cport = client[0]["sport"]
        syns = [p for p in client if p["flags"] == "S"]
        synack = next((p for p in pkts if p["sport"] == server_port and p["flags"] == "SA"), None)
        seen = set()
        next_seq = {}       # 向きごとの「次に来るはずの seq」（これまでの seq + 長さ の最大）
        retrans = 0
        sent = 0
        last_ack = None
        dup_acks = 0
        for p in pkts:
            if p["sport"] == cport and p["length"] == 0 and p["flags"] == "A":
                if p["ack"] == last_ack:
                    dup_acks += 1
                last_ack = p["ack"]
            if p["length"] <= 0:
                continue
            end = (p["seq"] + p["length"]) % 2 ** 32
            nxt = next_seq.get(p["sport"])
            first_time = (p["sport"], p["seq"]) not in seen
            seen.add((p["sport"], p["seq"]))
            if p["sport"] == server_port and first_time:
                sent += p["length"]
            if nxt is not None and (p["seq"] - nxt) % 2 ** 32 > 2 ** 31:
                retrans += 1        # 次に来るはずの位置より前：送り直し（または順番の入れかわり）
            else:
                next_seq[p["sport"]] = end
        req = next((p for p in pkts if p["sport"] == cport and p["length"] > 0), None)
        res = next((p for p in pkts if p["sport"] == server_port and p["length"] > 0), None)
        result.append({
            "client_port": cport,
            "start": pkts[0]["ts"],
            "duration_ms": (pkts[-1]["ts"] - pkts[0]["ts"]) * 1000,
            "syn": len(syns),
            "handshake_ms": (synack["ts"] - syns[0]["ts"]) * 1000 if syns and synack else None,
            "retrans": retrans,
            "dup_acks": dup_acks,
            "bytes": sent,
            "wait_ms": (res["ts"] - req["ts"]) * 1000 if req and res else None,
            "max_gap_ms": max(((b["ts"] - a["ts"]) * 1000 for a, b in zip(pkts, pkts[1:])), default=0.0),
        })
    result.sort(key=lambda c: c["start"])
    return result


def summary(conns):
    """{"conns": 接続の数, "syn_retry": SYN を送り直した接続の数, "data_retrans": 中身を送り直した接続の数, "dup_acks": 重複した ACK の合計,
    "long_gap": パケットの間が150ミリ秒以上空いた接続の数}"""
    return {
        "conns": len(conns),
        "syn_retry": sum(1 for c in conns if c["syn"] > 1),
        "data_retrans": sum(1 for c in conns if c["retrans"] > 0),
        "dup_acks": sum(c["dup_acks"] for c in conns),
        "long_gap": sum(1 for c in conns if c["max_gap_ms"] >= 150),
    }
