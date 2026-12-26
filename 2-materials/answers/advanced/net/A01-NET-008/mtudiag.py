"""パケットの記録（pcap）から、経路の MTU の問題を見つける（A01-NET-008-H2 の模範解答）。"""

import struct


def read_frames(path):
    """pcap の全部の記録を [(時刻の秒, 記録されたバイト列, もとの長さ)] で返す。リンクの種類は Ethernet（1）だけ。"""
    data = open(path, "rb").read()
    magic = data[:4]
    if magic in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1"):
        e = "<"
    elif magic in (b"\xa1\xb2\xc3\xd4", b"\xa1\xb2\x3c\x4d"):
        e = ">"
    else:
        raise ValueError("pcap ではない")
    frac = 1e-9 if magic in (b"\x4d\x3c\xb2\xa1", b"\xa1\xb2\x3c\x4d") else 1e-6
    if struct.unpack(e + "I", data[20:24])[0] != 1:
        raise ValueError("Ethernet ではない")
    pos, out = 24, []
    while pos + 16 <= len(data):
        sec, sub, incl, orig = struct.unpack(e + "IIII", data[pos:pos + 16])
        pos += 16
        out.append((sec + sub * frac, data[pos:pos + incl], orig))
        pos += incl
    return out


def tcp_mss(opts):
    """TCP のオプションから MSS を探す。なければ None。"""
    i = 0
    while i < len(opts):
        kind = opts[i]
        if kind == 0:
            break
        if kind == 1:
            i += 1
            continue
        if i + 1 >= len(opts):
            break
        ln = opts[i + 1]
        if ln < 2:
            break
        if kind == 2 and ln == 4:
            return struct.unpack("!H", opts[i + 2:i + 4])[0]
        i += ln
    return None


def ip4(b):
    return ".".join(str(x) for x in b)


def parse(frame):
    """Ethernet の IPv4 を辞書に（TCP と ICMP）。それ以外は None。

    共通：src・dst・df（Don't Fragment）・total（IP の全体の長さ）・proto（"tcp"・"icmp"・番号）
    TCP：sport・dport・seq・flags（"S"・"SA"・"A" など、SFRPA の順）・payload（中身の長さ）・mss
    ICMP：type・code・mtu（type 3 code 4 のときの次の MTU。それ以外は None）・orig_dst（中に入っている元のパケットの宛先）
    """
    if len(frame) < 34 or frame[12:14] != b"\x08\x00":
        return None
    ip = frame[14:]
    ihl = (ip[0] & 0x0F) * 4
    total = struct.unpack("!H", ip[2:4])[0]
    flags = struct.unpack("!H", ip[6:8])[0]
    proto = ip[9]
    d = {"src": ip4(ip[12:16]), "dst": ip4(ip[16:20]), "df": bool(flags & 0x4000), "total": total}
    body = ip[ihl:]
    if proto == 6:
        sport, dport, seq, _ack, off, fl = struct.unpack("!HHIIBB", body[:14])
        thl = (off >> 4) * 4
        d.update(proto="tcp", sport=sport, dport=dport, seq=seq,
                 flags="".join(c for c, bit in zip("SFRPA", (2, 1, 4, 8, 16)) if fl & bit),
                 payload=total - ihl - thl, mss=tcp_mss(body[20:thl]) if fl & 2 else None)
    elif proto == 1:
        t, c = body[0], body[1]
        mtu = struct.unpack("!H", body[6:8])[0] if (t, c) == (3, 4) else None
        inner = body[8:]
        d.update(proto="icmp", type=t, code=c, mtu=mtu, orig_dst=ip4(inner[16:20]) if len(inner) >= 20 else None)
    else:
        d["proto"] = proto
    return d


def diagnose(packets, server_port=8080):
    """packets は parse の結果のリスト（None は除く）。

    返すもの：client_mss・server_mss（SYN・SYN-ACK で伝えた最初の値）、max_server_total（サーバーが送った IP の最大の長さ）、
    retrans（サーバーが送った、中身のある同じ (宛先ポート, seq) の2回目以降の数）、retrans_max_total（その最大の長さ）、
    ptb（ICMP の「分けないと通れない」で知らされた MTU の、重なりのない小さい順のリスト）、
    verdict："blackhole"（ptb がなく、1400バイト以上の再送がある）・"pmtu"（ptb がある）・"ok"
    """
    client_mss = server_mss = None
    max_total, seen, retrans, rmax, ptb = 0, set(), 0, 0, set()
    for p in packets:
        if p.get("proto") == "icmp" and p.get("mtu"):
            ptb.add(p["mtu"])
        if p.get("proto") != "tcp":
            continue
        if p["flags"] == "S" and p["dport"] == server_port and client_mss is None:
            client_mss = p["mss"]
        if p["flags"] == "SA" and p["sport"] == server_port and server_mss is None:
            server_mss = p["mss"]
        if p["sport"] == server_port and p["payload"] > 0:
            max_total = max(max_total, p["total"])
            key = (p["dport"], p["seq"])
            if key in seen:
                retrans += 1
                rmax = max(rmax, p["total"])
            seen.add(key)
    verdict = "pmtu" if ptb else ("blackhole" if rmax >= 1400 else "ok")
    return {"client_mss": client_mss, "server_mss": server_mss, "max_server_total": max_total,
            "retrans": retrans, "retrans_max_total": rmax, "ptb": sorted(ptb), "verdict": verdict}
