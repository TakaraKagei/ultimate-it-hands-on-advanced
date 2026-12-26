"""Linux の TCP_INFO を読む（A01-NET-002-H1 の模範解答）。

形は Linux の /usr/include/linux/tcp.h の struct tcp_info。最初の8バイトは u8、そのあとは u32 と u64 が並ぶ。
"""

import socket
import struct

STATES = {1: "ESTABLISHED", 2: "SYN_SENT", 3: "SYN_RECV", 4: "FIN_WAIT1", 5: "FIN_WAIT2", 6: "TIME_WAIT",
          7: "CLOSE", 8: "CLOSE_WAIT", 9: "LAST_ACK", 10: "LISTEN", 11: "CLOSING"}
CA_STATES = {0: "Open", 1: "Disorder", 2: "CWR", 3: "Recovery", 4: "Loss"}

# (名前, 位置, 形)
FIELDS = [
    ("rto_us", 8, "I"), ("snd_mss", 16, "I"), ("unacked", 24, "I"), ("lost", 32, "I"), ("retrans", 36, "I"),
    ("rtt_us", 68, "I"), ("rttvar_us", 72, "I"), ("snd_ssthresh", 76, "I"), ("snd_cwnd", 80, "I"),
    ("total_retrans", 100, "I"), ("bytes_acked", 120, "Q"), ("min_rtt_us", 148, "I"),
    ("delivery_rate", 160, "Q"), ("busy_us", 168, "Q"), ("rwnd_limited_us", 176, "Q"),
    ("sndbuf_limited_us", 184, "Q"), ("snd_wnd", 228, "I"),
]
SIZE = 232


def parse(raw):
    """TCP_INFO のバイト列を辞書にする。短すぎれば ValueError。"""
    if len(raw) < SIZE:
        raise ValueError(f"TCP_INFO が短すぎます（{len(raw)}バイト）")
    out = {"state": STATES.get(raw[0], str(raw[0])), "ca_state": CA_STATES.get(raw[1], str(raw[1]))}
    for name, off, fmt in FIELDS:
        out[name] = struct.unpack_from("<" + fmt, raw, off)[0]
    out["ssthresh_infinite"] = out["snd_ssthresh"] >= 0x7FFFFFFF
    out["cwnd_bytes"] = out["snd_cwnd"] * out["snd_mss"]
    return out


def get(sock):
    """つながっているソケットの TCP_INFO を読んで parse する（Linux だけ）。"""
    return parse(sock.getsockopt(socket.IPPROTO_TCP, socket.TCP_INFO, 256))


def limited_by(info):
    """送る速さを、何が抑えていたかの割合 {"rwnd": 0〜1, "sndbuf": 0〜1}。busy が0なら両方0。"""
    busy = info["busy_us"]
    if busy == 0:
        return {"rwnd": 0.0, "sndbuf": 0.0}
    return {"rwnd": info["rwnd_limited_us"] / busy, "sndbuf": info["sndbuf_limited_us"] / busy}
