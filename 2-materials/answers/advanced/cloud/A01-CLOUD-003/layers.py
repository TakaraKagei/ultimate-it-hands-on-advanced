"""A01-CLOUD-003-H1 の模範解答：セキュリティグループとネットワーク ACL を重ね、パケットごとに判定して、フローログを作る。

根拠（Amazon VPC ユーザーガイド）：
- ネットワーク ACL はステートレス。番号の小さいルールから順に見て、最初に当てはまったものを使う。どれにも当たらなければ拒否（*）
- セキュリティグループはステートフル。許可のルールだけを書く。許した通信の応答は、ルールに関係なく通る
- フローログの既定の形式：version account-id interface-id srcaddr dstaddr srcport dstport protocol packets bytes start end action log-status
"""

import ipaddress


def in_cidr(ip, cidr):
    return ipaddress.ip_address(ip) in ipaddress.ip_network(cidr)


def rule_matches(rule, pkt, peer):
    """プロトコル（-1 は全部）・相手のアドレス・宛先のポート（TCP/UDP のときだけ）が当てはまるか。"""
    if rule["proto"] != -1 and rule["proto"] != pkt["proto"]:
        return False
    if not in_cidr(peer, rule["cidr"]):
        return False
    if pkt["proto"] in (6, 17) and "from" in rule:
        return rule["from"] <= pkt["dport"] <= rule["to"]
    return True


def nacl_decide(nacl, direction, pkt, local):
    """("allow" か "deny", 決めたルールの番号か "*")。direction は "inbound" か "outbound"。"""
    peer = pkt["src"] if direction == "inbound" else pkt["dst"]
    for r in sorted(nacl[direction], key=lambda r: r["rule"]):
        if rule_matches(r, pkt, peer):
            return r["action"], r["rule"]
    return "deny", "*"


def sg_allows(sg, direction, pkt):
    """許可のルールのどれかに当てはまれば True（順番はない）。"""
    peer = pkt["src"] if direction == "inbound" else pkt["dst"]
    return any(rule_matches(r, pkt, peer) for r in sg[direction])


def flow_key(p):
    a, b = (p["src"], p["sport"]), (p["dst"], p["dport"])
    return (p["proto"],) + tuple(sorted([a, b]))


def run(packets, sg, nacl, local):
    """パケットごとの "ACCEPT"・"REJECT"・None（最初のパケットが拒否された流れの、相手からの返事。実際には送られない）。
    入ってくるとき：ACL（入り）→ SG（入り）。出ていくとき：SG（出）→ ACL（出）。
    SG は、流れの最初のパケットを SG が通したら、その流れの両方向を通す（ステートフル）。ACL は毎回ルールを見る。"""
    flows, out = {}, []
    for p in packets:
        if local not in (p["src"], p["dst"]):
            out.append(None)
            continue
        direction = "inbound" if p["dst"] == local else "outbound"
        k = flow_key(p)
        f = flows.get(k)
        first = f is None
        if first:
            f = flows[k] = {"init": (p["src"], p["sport"]), "sg": False, "dead": False}
        from_init = (p["src"], p["sport"]) == f["init"]
        if f["dead"] and not from_init:
            out.append(None)
            continue
        sg_ok = f["sg"] or sg_allows(sg, direction, p)
        acl_ok = nacl_decide(nacl, direction, p, local)[0] == "allow"
        if direction == "inbound":
            ok = acl_ok and sg_ok
            sg_passed = acl_ok and sg_ok
        else:
            ok = sg_ok and acl_ok
            sg_passed = sg_ok
        if first:
            f["sg"] = sg_passed and from_init
            f["dead"] = not ok
        out.append("ACCEPT" if ok else "REJECT")
    return out


def flow_records(packets, actions, window=600, account="111122223333", eni="eni-0a1b2c3d4e5f60718"):
    """フローログの既定の形式の行のリスト。同じ (送り元, 宛先, ポート, プロトコル, 結果) を、最初のパケットからの
    window 秒ごとの区切りでまとめる。start・end は Unix 秒（切り捨て）。並びは (start, srcaddr, dstaddr, srcport, dstport, action)。"""
    pairs = [(p, a) for p, a in zip(packets, actions) if a]
    if not pairs:
        return []
    t0 = min(p["t"] for p, _ in pairs)
    groups = {}
    for p, a in pairs:
        k = (p["src"], p["dst"], p["sport"], p["dport"], p["proto"], a, int((p["t"] - t0) // window))
        g = groups.setdefault(k, {"packets": 0, "bytes": 0, "start": p["t"], "end": p["t"]})
        g["packets"] += 1
        g["bytes"] += p["bytes"]
        g["start"] = min(g["start"], p["t"])
        g["end"] = max(g["end"], p["t"])
    rows = []
    for (src, dst, sp, dp, proto, a, _), g in groups.items():
        rows.append((int(g["start"]), src, dst, sp, dp, a,
                     f"2 {account} {eni} {src} {dst} {sp} {dp} {proto} {g['packets']} {g['bytes']} "
                     f"{int(g['start'])} {int(g['end'])} {a} OK"))
    return [r[-1] for r in sorted(rows)]
