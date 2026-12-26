"""A01-NET-001-H2 のチェック内容。パケットの辞書は、H1 と同じ形で作る。"""

from pathlib import Path

from helpers import load

HERE = Path(__file__).resolve().parent


def P(t, sport, dport, seq, ack, flags, length=0):
    return {"ts": t, "src": "127.0.0.1", "dst": "127.0.0.1", "sport": sport, "dport": dport,
            "seq": seq, "ack": ack, "flags": flags, "win": 65535, "length": length}


def conn(t0, port, lose_syn=False, lose_data=False):
    """1つの接続。lose_syn：SYN-ACK が届かず、1秒後に SYN を送り直す。lose_data：2つ目の中身が届かず、送り直す。"""
    out = [P(t0, port, 8080, 100, 0, "S")]
    t = t0
    if lose_syn:
        t += 1.0
        out.append(P(t, port, 8080, 100, 0, "S"))
    out += [P(t + 0.02, 8080, port, 900, 101, "SA"), P(t + 0.021, port, 8080, 101, 901, "A"),
            P(t + 0.022, port, 8080, 101, 901, "PA", 40), P(t + 0.045, 8080, port, 901, 141, "A", 1000)]
    if lose_data:
        out += [P(t + 0.046, 8080, port, 2901, 141, "A", 1000), P(t + 0.047, port, 8080, 141, 1901, "A"),
                P(t + 0.048, 8080, port, 3901, 141, "PA", 500), P(t + 0.049, port, 8080, 141, 1901, "A"),
                P(t + 0.30, 8080, port, 1901, 141, "A", 1000), P(t + 0.301, port, 8080, 141, 4401, "A")]
    else:
        out += [P(t + 0.046, 8080, port, 1901, 141, "A", 1000), P(t + 0.047, 8080, port, 2901, 141, "A", 1000),
                P(t + 0.048, 8080, port, 3901, 141, "PA", 500), P(t + 0.049, port, 8080, 141, 4401, "A")]
    return out


def test_1_接続ごとにまとめる():
    F = load("tcpflow")
    pk = sorted(conn(10.0, 40001) + conn(10.01, 40002), key=lambda p: p["ts"])
    cs = F.analyze(pk, 8080)
    assert [c["client_port"] for c in cs] == [40001, 40002], "始まった順"
    c = cs[0]
    assert c["syn"] == 1 and c["retrans"] == 0 and c["dup_acks"] == 0
    assert abs(c["handshake_ms"] - 20) < 0.01 and abs(c["wait_ms"] - 23) < 0.01
    assert c["bytes"] == 3500 and abs(c["duration_ms"] - 49) < 0.01
    assert abs(c["max_gap_ms"] - 23) < 0.01


def test_2_送り直しを見つける():
    F = load("tcpflow")
    cs = F.analyze(conn(0.0, 40001, lose_syn=True) + conn(5.0, 40002, lose_data=True), 8080)
    a, b = cs
    assert a["syn"] == 2 and abs(a["handshake_ms"] - 1020) < 0.01 and a["max_gap_ms"] >= 999
    assert b["retrans"] == 1, "次に来るはずの位置より前の seq は、送り直し"
    assert b["dup_acks"] == 1, "同じ ack の番号の ACK（中身なし）をくり返した"
    assert b["bytes"] == 3500, "送り直した分も、1回は数える"
    assert abs(b["max_gap_ms"] - 251) < 0.01
    s = F.summary(cs)
    assert s["conns"] == 2 and s["syn_retry"] == 1 and s["data_retrans"] == 1 and s["dup_acks"] == 1 and s["long_gap"] == 2


def test_3_同じポートの使い回しと本物():
    F = load("tcpflow")
    first = conn(0.0, 40001)
    second = [dict(p, seq=p["seq"] + 7000 if p["sport"] == 40001 else p["seq"],
                   ack=p["ack"] + 7000 if p["dport"] == 40001 and p["ack"] else p["ack"]) for p in conn(2.0, 40001)]
    assert len(F.analyze(first + second, 8080)) == 2, "新しい seq の SYN からは、別の接続"
    R = load("pcapread")
    s = F.summary(F.analyze(R.read_pcap(HERE.parent / "sample.pcap"), 8080))
    assert s["conns"] == 40 and s["syn_retry"] == 3 and s["data_retrans"] == 15 and s["long_gap"] == 10
