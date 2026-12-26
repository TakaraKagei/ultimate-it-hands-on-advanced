"""A01-NET-004-H2 のチェック内容。"""

from helpers import load


def close(a, b):
    return all(abs(x - y) < 1e-9 for x, y in zip(a, b)) and len(a) == len(b)


def test_1_送る順番():
    H = load("holsim")
    assert H.schedule(3, 2) == [0, 1, 2, 0, 1, 2]
    assert H.schedule(3, 2, "fifo") == [0, 0, 1, 1, 2, 2]
    for args in ((0, 2), (2, 0), (2, 2, "lifo")):
        try:
            H.schedule(*args)
        except ValueError:
            pass
        else:
            raise AssertionError(f"schedule{args} は ValueError")


def test_2_着く時刻():
    H = load("holsim")
    s = H.schedule(2, 2)
    assert close(H.arrivals(s), [0.05, 0.051, 0.052, 0.053])
    assert close(H.arrivals(s, [1], gap=0.01, owd=0.1, rtt=0.2), [0.1, 0.31, 0.12, 0.13])


def test_3_そろう時刻():
    H = load("holsim")
    s = H.schedule(2, 2)                                   # [0, 1, 0, 1]
    a = H.arrivals(s, [0], gap=0.01, owd=0.1, rtt=0.2)     # 最初のパケット（ストリーム0）が遅れる
    assert close(H.complete(s, a, "tcp"), [0.3, 0.3]), "TCP では、ストリーム1も待たされる"
    assert close(H.complete(s, a, "quic"), [0.3, 0.13]), "QUIC では、ストリーム1は待たない"
    assert H.held(s, a, "tcp") == 3 and H.held(s, a, "quic") == 1
    try:
        H.complete(s, a, "udp")
    except ValueError:
        pass
    else:
        raise AssertionError("mode が tcp・quic 以外なら ValueError")


def test_4_くらべる():
    H = load("holsim")
    r = H.compare(4, 3, [1])
    assert r["tcp_blocked"] == 4 and r["quic_blocked"] == 1
    assert r["tcp_held"] == 10 and r["quic_held"] == 2
    assert close(r["base"], [0.058, 0.059, 0.060, 0.061])
    r = H.compare(4, 3, [])
    assert r["tcp_blocked"] == r["quic_blocked"] == r["tcp_held"] == r["quic_held"] == 0
    r = H.compare(3, 2, [0], order="fifo", gap=0.01, owd=0.1, rtt=0.2)
    assert r["quic_held"] == 1 and r["tcp_held"] == 5
