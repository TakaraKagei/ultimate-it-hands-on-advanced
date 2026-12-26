"""A01-NET-002-H2 のチェック内容。"""

from helpers import load


def close(a, b):
    return abs(a - b) < 1e-9


def test_1_BDPと受信ウィンドウ():
    M = load("tcpmodel")
    assert close(M.bdp(100e6, 0.1), 1_250_000)
    assert close(M.bdp(50e6, 0.15), 937_500)
    assert close(M.window_limited_bps(65536, 0.1), 5_242_880)


def test_2_スロースタートの往復():
    M = load("tcpmodel")
    assert M.rounds(0) == 0
    assert M.rounds(14480) == 1 and M.rounds(14481) == 2, "1往復目は 10 × 1448 バイト"
    assert [M.rounds(n) for n in (100_000, 1_000_000, 10_000_000)] == [3, 7, 10]
    assert M.rounds(10_000_000, cap=1_250_000) == 14, "1往復の上限があると、往復が増える"
    assert M.rounds(1, init_cwnd=1, mss=1) == 1
    for bad in ({"init_cwnd": 0}, {"mss": 0}, {"cap": 0}):
        try:
            M.rounds(1000, **bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{bad} は ValueError")


def test_3_転送時間の見積もり():
    M = load("tcpmodel")
    assert close(M.transfer_time(100_000, 0.05, 100e6), 0.2), "握手1往復 ＋ データ3往復"
    assert close(M.transfer_time(10_000_000, 0.1, 100e6), 1.5)
    assert close(M.transfer_time(4_000_000, 0.1, 100e6, rwnd=65536), 6.4), "受信ウィンドウ64KBなら、1往復64KBまで"
    assert M.transfer_time(1_000_000, 0.2, 100e6) > M.transfer_time(1_000_000, 0.01, 100e6)
