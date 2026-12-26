"""A01-CLOUD-003-H2 の模範解答：フローログを調べ、WAF のルールで HTTP の要求を判定する。

WAF の根拠（AWS WAF 開発者ガイド）：ルールは優先度の数の小さい順。Allow・Block は評価を止める（終わりの動作）。
Count は数えるだけで、次のルールへ進む。どのルールでも止まらなければ、既定の動作（Allow か Block）。
レートベースのルールの評価の窓は 60・120・300・600 秒、上限は 10 以上。
このレッスンでは、窓の中の要求の数を、要求のたびに数える（本物の WAF は、決まった間隔で数えて止める）。
"""

import ipaddress
from urllib.parse import unquote_plus

FIELDS = ["version", "account-id", "interface-id", "srcaddr", "dstaddr", "srcport", "dstport", "protocol",
          "packets", "bytes", "start", "end", "action", "log-status"]
INTS = {"version", "srcport", "dstport", "protocol", "packets", "bytes", "start", "end"}


def parse(line):
    vals = line.split()
    if len(vals) != len(FIELDS):
        raise ValueError(f"項目の数が {len(FIELDS)} ではない：{line}")
    return {k: int(v) if k in INTS else v for k, v in zip(FIELDS, vals)}


def summary(records):
    """{"ACCEPT": {"records", "packets", "bytes"}, "REJECT": {...}}。"""
    out = {a: {"records": 0, "packets": 0, "bytes": 0} for a in ("ACCEPT", "REJECT")}
    for r in records:
        s = out[r["action"]]
        s["records"] += 1
        s["packets"] += r["packets"]
        s["bytes"] += r["bytes"]
    return out


def top_sources(records, n=3, action=None):
    """送り元ごとのバイト数の多い順 [(srcaddr, bytes)]。同じならアドレスの順。"""
    agg = {}
    for r in records:
        if action is None or r["action"] == action:
            agg[r["srcaddr"]] = agg.get(r["srcaddr"], 0) + r["bytes"]
    return sorted(agg.items(), key=lambda x: (-x[1], x[0]))[:n]


def port_scans(records, min_ports=20):
    """拒否された記録で、異なる宛先のポートが min_ports 以上の送り元 {srcaddr: ポートの数}。"""
    ports = {}
    for r in records:
        if r["action"] == "REJECT":
            ports.setdefault(r["srcaddr"], set()).add(r["dstport"])
    return {s: len(p) for s, p in ports.items() if len(p) >= min_ports}


def _norm(s):
    return unquote_plus(s or "").lower()


def check_acl(acl):
    for r in acl["rules"]:
        rate = r["statement"].get("rate")
        if rate:
            if rate["window"] not in (60, 120, 300, 600):
                raise ValueError(f"{r['name']}：窓は 60・120・300・600 秒のどれか")
            if rate["limit"] < 10:
                raise ValueError(f"{r['name']}：上限は 10 以上")
            if r["action"] == "Allow":
                raise ValueError(f"{r['name']}：レートベースのルールに Allow は使えない")
    if acl["default"] not in ("Allow", "Block"):
        raise ValueError("既定の動作は Allow か Block")


def waf(requests, acl):
    """要求ごとの {"action", "rule", "counted"}。rule は決めたルールの名前（既定の動作なら None）。
    文：ip_set（CIDR のリスト）・contains（field の値を URL デコード・小文字にして、どれかを含む）・
    rate（同じ IP の、窓の中の要求の数がこの要求を含めて limit を超えたら当てはまる。path があればそのパスだけ数える）。"""
    check_acl(acl)
    rules = sorted(acl["rules"], key=lambda r: r["priority"])
    seen = {}                      # (ルール名, IP) → 数えた要求の時刻
    out = []
    for q in sorted(requests, key=lambda q: q["t"]):
        counted, decided = [], None
        for r in rules:
            st = r["statement"]
            if "ip_set" in st:
                hit = any(ipaddress.ip_address(q["ip"]) in ipaddress.ip_network(c) for c in st["ip_set"])
            elif "contains" in st:
                v = _norm(q.get(st["contains"]["field"], ""))
                hit = any(x.lower() in v for x in st["contains"]["values"])
            elif "rate" in st:
                rt = st["rate"]
                hit = False
                if rt.get("path") in (None, q["path"]):
                    ts = [t for t in seen.get((r["name"], q["ip"]), []) if t > q["t"] - rt["window"]] + [q["t"]]
                    seen[(r["name"], q["ip"])] = ts
                    hit = len(ts) > rt["limit"]
            else:
                raise ValueError(f"知らない文：{st}")
            if not hit:
                continue
            if r["action"] == "Count":
                counted.append(r["name"])
                continue
            decided = r
            break
        out.append({"action": decided["action"] if decided else acl["default"],
                    "rule": decided["name"] if decided else None, "counted": counted})
    return out
