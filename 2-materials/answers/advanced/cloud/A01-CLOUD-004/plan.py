"""A01-CLOUD-004-H1 の模範解答：組織の SCP の道筋・アドレスの割り当て・Transit Gateway の経路を調べる。

Transit Gateway の根拠（AWS の文書）：つなぎ口（アタッチメント）は1つの経路の表に関連づけ、いくつもの表に経路を伝えられる。
いちばん細かい（接頭辞の長い）経路を使う。同じ宛先なら、静的な経路が伝えた経路より優先。ブラックホールは捨てる。
ピアリングのつなぎ口は、静的な経路だけ。
"""

import ipaddress


def scp_path(org, account):
    """[(段の名前, [SCP])] をルートからアカウントの OU まで。アカウントの段は ("account", [])。"""
    nodes = {n["name"]: n for n in org["nodes"]}
    chain, cur = [], org["accounts"][account]
    while cur:
        chain.append((cur, list(nodes[cur]["scps"])))
        cur = nodes[cur]["parent"]
    return list(reversed(chain)) + [("account", [])]


def allocate(supernet, requests):
    """requests（[(名前, 接頭辞の長さ)]）に、supernet の中の重ならない範囲を割り当てる。
    大きい範囲（接頭辞が短い）から順に、同じなら名前の順に、空いているいちばん前のところへ。入らなければ ValueError。"""
    net = ipaddress.ip_network(supernet)
    used, out = [], {}
    for name, plen in sorted(requests, key=lambda r: (r[1], r[0])):
        if plen < net.prefixlen:
            raise ValueError(f"{name}：{supernet} より大きい")
        for cand in net.subnets(new_prefix=plen):
            if not any(cand.overlaps(u) for u in used):
                used.append(cand)
                out[name] = str(cand)
                break
        else:
            raise ValueError(f"{name}：空きがない")
    return {name: out[name] for name, _ in requests}


def overlaps(cidrs):
    """{名前: CIDR} のうち、重なる組 [(名前, 名前)]（名前の順）。"""
    items = sorted(cidrs.items())
    nets = [(n, ipaddress.ip_network(c)) for n, c in items]
    return [(a, b) for i, (a, x) in enumerate(nets) for b, y in nets[i + 1:] if x.overlaps(y)]


def routes(tgw, table):
    """表の経路 [(CIDR, 行き先, "static" か "propagated")]。ピアリングは伝えられない。"""
    t = tgw["tables"][table]
    out = [(r["cidr"], r["target"], "static") for r in t["static"]]
    for a in t["propagations"]:
        att = tgw["attachments"][a]
        if att["type"] != "peering":
            out.append((att["cidr"], a, "propagated"))
    return out


def table_of(tgw, attachment):
    for name, t in tgw["tables"].items():
        if attachment in t["associations"]:
            return name
    return None


def lookup(tgw, attachment, ip):
    """attachment から ip へ送るときの (行き先, 使った CIDR)。行き先は つなぎ口の名前・"blackhole"・None（経路なし）。"""
    table = table_of(tgw, attachment)
    if table is None:
        return None, None
    addr = ipaddress.ip_address(ip)
    best = None
    for cidr, target, kind in routes(tgw, table):
        n = ipaddress.ip_network(cidr)
        if addr in n:
            key = (n.prefixlen, kind == "static")
            if best is None or key > best[0]:
                best = (key, target, cidr)
    return (best[1], best[2]) if best else (None, None)


def first_host(cidr):
    return str(next(ipaddress.ip_network(cidr).hosts()))


def reachable(tgw, src, dst):
    """src のつなぎ口から dst へ行けて、返事も戻るか（行きも帰りも、相手のつなぎ口に着く）。"""
    a = tgw["attachments"]
    go, _ = lookup(tgw, src, first_host(a[dst]["cidr"]))
    back, _ = lookup(tgw, dst, first_host(a[src]["cidr"]))
    return go == dst and back == src


def matrix(tgw):
    """{(src, dst): bool}（src と dst が違う全部の組）。"""
    names = sorted(tgw["attachments"])
    return {(s, d): reachable(tgw, s, d) for s in names for d in names if s != d}
