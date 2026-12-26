"""IPv6 のアドレス設計（A01-NET-007-H1 の模範解答）。"""

import ipaddress

SEGMENTS = {"pos": 1, "staff": 2, "guest": 3, "iot": 4}


def expand(addr):
    """省略のない形：8つのグループを、4桁ずつ。"""
    if addr.count("::") > 1:
        raise ValueError(":: は1回だけ")
    if "::" in addr:
        left, right = addr.split("::")
        lg = left.split(":") if left else []
        rg = right.split(":") if right else []
        groups = lg + ["0"] * (8 - len(lg) - len(rg)) + rg
    else:
        groups = addr.split(":")
    if len(groups) != 8 or any(not 1 <= len(g) <= 4 for g in groups):
        raise ValueError(f"IPv6 アドレスではない：{addr}")
    int("".join(groups), 16)
    return ":".join(g.lower().zfill(4) for g in groups)


def compress(addr):
    """RFC 5952 の形：先頭の0を消す。いちばん長い0の並び（2つ以上、同じ長さなら前）を :: に。小文字。"""
    groups = [format(int(g, 16), "x") for g in expand(addr).split(":")]
    best, run = (-1, 0), (-1, 0)
    for i, g in enumerate(groups + ["x"]):
        if g == "0":
            run = (run[0], run[1] + 1) if run[1] else (i, 1)
        else:
            if run[1] > best[1]:
                best = run
            run = (-1, 0)
    if best[1] < 2:
        return ":".join(groups)
    s, n = best
    return ":".join(groups[:s]) + "::" + ":".join(groups[s + n:])


def eui64(mac):
    """MAC（48ビット）から、修正 EUI-64 のインターフェース ID：真ん中に ff:fe、最初のバイトの U/L ビットを反転。"""
    b = [int(x, 16) for x in mac.replace("-", ":").split(":")]
    if len(b) != 6:
        raise ValueError("MAC は6バイト")
    b[0] ^= 0x02
    w = b[:3] + [0xFF, 0xFE] + b[3:]
    return ":".join(format((w[i] << 8) | w[i + 1], "x") for i in range(0, 8, 2))


def link_local(mac):
    return compress("fe80::" + eui64(mac))


def _site(site48):
    net = ipaddress.IPv6Network(site48)
    if net.prefixlen != 48:
        raise ValueError("/48 を渡す")
    return net


def store_prefix(site48, store):
    """店ごとの /56（店の番号 0〜255）。"""
    if not 0 <= store <= 255:
        raise ValueError("店の番号は0〜255")
    net = _site(site48)
    return str(ipaddress.IPv6Network((int(net.network_address) + (store << 72), 56)))


def segment_prefix(site48, store, segment):
    """店の /56 の中の、用途ごとの /64（SEGMENTS の番号を、/56 の次の8ビットに）。"""
    if segment not in SEGMENTS:
        raise ValueError(f"知らない用途：{segment}")
    base = ipaddress.IPv6Network(store_prefix(site48, store))
    return str(ipaddress.IPv6Network((int(base.network_address) + (SEGMENTS[segment] << 64), 64)))


def locate(site48, addr):
    """アドレスが、どの店のどの用途かを (店の番号, 用途) で返す。用途の番号が知らないものなら用途は None。範囲の外なら None。"""
    net = _site(site48)
    a = ipaddress.IPv6Address(addr)
    if a not in net:
        return None
    off = int(a) - int(net.network_address)
    store, seg = (off >> 72) & 0xFF, (off >> 64) & 0xFF
    names = {v: k for k, v in SEGMENTS.items()}
    return (store, names.get(seg))
