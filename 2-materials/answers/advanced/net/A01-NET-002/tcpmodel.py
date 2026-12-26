"""TCP の転送時間を、往復の回数で見積もる（A01-NET-002-H2 の模範解答）。"""


def bdp(bw_bps, rtt_s):
    """帯域と遅延の積（バイト）。回線を満たすのに、送ったまま返事を待てる量。"""
    return bw_bps / 8 * rtt_s


def rounds(size, init_cwnd=10, mss=1448, cap=None):
    """size バイトを送り終えるのに必要な往復の回数。

    1往復目は init_cwnd × mss バイト、そのあと往復ごとに倍（スロースタート）。
    cap（バイト）を付けると、1往復で送れる量は cap まで（受信ウィンドウや BDP の上限）。
    """
    if size <= 0:
        return 0
    if init_cwnd < 1 or mss < 1 or (cap is not None and cap <= 0):
        raise ValueError("init_cwnd・mss・cap は正の数")
    sent, window, n = 0, init_cwnd * mss, 0
    while sent < size:
        w = window if cap is None else min(window, cap)
        sent += w
        window *= 2
        n += 1
    return n


def transfer_time(size, rtt_s, bw_bps, rwnd=None, init_cwnd=10, mss=1448):
    """新しく接続して size バイトを受け取るまでの見積もり（秒）。

    握手の1往復 ＋ データの往復の回数 × rtt。1往復で送れる量の上限は、BDP と rwnd の小さいほう。
    """
    cap = bdp(bw_bps, rtt_s)
    if rwnd is not None:
        cap = min(cap, rwnd)
    return rtt_s * (1 + rounds(size, init_cwnd, mss, cap))


def window_limited_bps(rwnd, rtt_s):
    """受信ウィンドウで抑えられたときの、いちばん速い速さ（ビット毎秒）。"""
    return rwnd * 8 / rtt_s
