"""チェックのための、小さな pcap を作る部品（Ethernet・IPv4・TCP）。"""

import struct


def frame(src_port, dst_port, seq, ack, flags, payload=b"", src=(127, 0, 0, 1), dst=(127, 0, 0, 1), opts=b""):
    bits = {"F": 0x01, "S": 0x02, "R": 0x04, "P": 0x08, "A": 0x10}
    fl = sum(bits[c] for c in flags)
    off = (20 + len(opts)) // 4
    tcp = struct.pack("!HHIIHHHH", src_port, dst_port, seq, ack, (off << 12) | fl, 65535, 0, 0) + opts + payload
    ip = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(tcp), 0, 0, 64, 6, 0, bytes(src), bytes(dst)) + tcp
    return b"\x00" * 12 + b"\x08\x00" + ip


def pcap(frames, big_endian=False, nano=False, snap=None, linktype=1):
    """frames：(秒, フレーム) のリスト。snap を付けると、記録を snap バイトで切る（tcpdump -s のように）。"""
    e = ">" if big_endian else "<"
    magic = 0xA1B23C4D if nano else 0xA1B2C3D4
    out = struct.pack(e + "IHHiIII", magic, 2, 4, 0, 0, 65535, linktype)
    for t, f in frames:
        sec = int(t)
        frac = round((t - sec) * (1e9 if nano else 1e6))
        data = f[:snap] if snap else f
        out += struct.pack(e + "IIII", sec, frac, len(data), len(f)) + data
    return out
