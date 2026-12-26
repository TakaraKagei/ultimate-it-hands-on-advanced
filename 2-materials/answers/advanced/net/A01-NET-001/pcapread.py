"""pcap ファイルを読み、TCP のパケットを取り出す（A01-NET-001-H1 の模範解答）。

tcpdump -i lo -w で記録した、昔からある pcap の形式（Ethernet）だけを読む。
"""

import struct

FLAG_NAMES = [(0x02, "S"), (0x01, "F"), (0x04, "R"), (0x08, "P"), (0x10, "A")]


def flags_text(bits):
    """TCP のフラグのビットを、"S"・"SA"・"PA"・"FA" のような文字列にする（S, F, R, P, A の順）。"""
    return "".join(name for bit, name in FLAG_NAMES if bits & bit)


def read_header(data):
    """pcap の最初の24バイトを読み、(バイトの並び "<" か ">", 時刻の細かさ 1e-6 か 1e-9, リンクの種類) を返す。"""
    if len(data) < 24:
        raise ValueError("pcap のヘッダーが短すぎます")
    magic = data[:4]
    table = {b"\xd4\xc3\xb2\xa1": ("<", 1e-6), b"\xa1\xb2\xc3\xd4": (">", 1e-6),
             b"\x4d\x3c\xb2\xa1": ("<", 1e-9), b"\xa1\xb2\x3c\x4d": (">", 1e-9)}
    if magic not in table:
        raise ValueError("pcap のファイルではありません（pcapng なら tcpdump -w で記録し直す）")
    endian, unit = table[magic]
    linktype = struct.unpack(endian + "I", data[20:24])[0] & 0x0FFFFFFF
    return endian, unit, linktype


def parse_tcp(frame):
    """Ethernet のフレーム（bytes）から、IPv4 の TCP なら辞書を返す。それ以外は None。"""
    if len(frame) < 14 or frame[12:14] != b"\x08\x00":
        return None
    ip = frame[14:]
    if len(ip) < 20 or ip[0] >> 4 != 4 or ip[9] != 6:
        return None
    ihl = (ip[0] & 0x0F) * 4
    total = struct.unpack("!H", ip[2:4])[0]
    tcp = ip[ihl:]
    if len(tcp) < 20:
        return None
    sport, dport, seq, ack, off_flags, win = struct.unpack("!HHIIHH", tcp[:16])
    off = (off_flags >> 12) * 4
    return {
        "src": ".".join(map(str, ip[12:16])), "dst": ".".join(map(str, ip[16:20])),
        "sport": sport, "dport": dport, "seq": seq, "ack": ack,
        "flags": flags_text(off_flags & 0x3F), "win": win,
        "length": total - ihl - off,          # 中身の長さ（記録を切っていても、IP の長さから求める）
    }


def read_pcap(path):
    """pcap を読み、TCP のパケットの辞書のリストを返す。辞書には ts（秒、float）も入れる。"""
    data = open(path, "rb").read()
    endian, unit, linktype = read_header(data)
    if linktype != 1:
        raise ValueError(f"Ethernet（1）ではないリンクの種類です：{linktype}")
    out = []
    pos = 24
    while pos + 16 <= len(data):
        sec, frac, incl, _orig = struct.unpack(endian + "IIII", data[pos:pos + 16])
        frame = data[pos + 16:pos + 16 + incl]
        pos += 16 + incl
        p = parse_tcp(frame)
        if p is not None:
            p["ts"] = sec + frac * unit
            out.append(p)
    return out
