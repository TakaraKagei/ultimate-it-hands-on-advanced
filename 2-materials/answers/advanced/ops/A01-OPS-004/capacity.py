"""A01-OPS-004-H2 模範解答：待ち行列の式で予想し、測り方のくせを確かめ、台数を見積もる。"""

import math

from loadtest import latency, pct


def erlang_c(c, lam, mu):
    """係 c 人・到着 lam 件/秒・1 人の処理 mu 件/秒のとき、待たされる確率（M/M/c）。lam >= c*mu なら 1。"""
    a = lam / mu
    if a >= c:
        return 1.0
    top = a ** c / math.factorial(c) * c / (c - a)
    return top / (sum(a ** k / math.factorial(k) for k in range(c)) + top)


def mmc_wait_ms(c, lam, mu):
    """待つ時間の平均（ms）。あふれるなら math.inf。"""
    if lam >= c * mu:
        return math.inf
    return erlang_c(c, lam, mu) / (c * mu - lam) * 1000


def scv(values):
    """ばらつきの大きさ：（標準偏差 ÷ 平均）の 2 乗。指数分布なら 1、いつも同じなら 0。"""
    n = len(values)
    m = sum(values) / n
    var = sum((v - m) ** 2 for v in values) / n
    return round(var / m ** 2, 4)


def gg_wait_ms(c, lam, mu, ca2, cs2):
    """Allen–Cunneen の近似：M/M/c の待ち × (着く間隔のばらつき + 処理のばらつき) ÷ 2。"""
    w = mmc_wait_ms(c, lam, mu)
    return w if w == math.inf else w * (ca2 + cs2) / 2


def measured_wait_ms(server_rows, t_from, t_to):
    """[t_from, t_to) に着いた、断られなかったリクエストの、待つ時間（start − arrive）の平均。"""
    rs = [r["start_ms"] - r["arrive_ms"] for r in server_rows if t_from <= r["arrive_ms"] < t_to and r["status"] != 503]
    return round(sum(rs) / len(rs), 2)


def omission(closed_rows, open_rows, q=0.99, slow_ms=500):
    """閉じた型と開いた型の、分位点と遅いものの数。"""
    out = {}
    for name, rows in (("closed", closed_rows), ("open", open_rows)):
        lat = [latency(r) for r in rows if r["status"] == 200]
        out[name] = {"count": len(lat), "q": round(pct(lat, q), 1), "slow": sum(v > slow_ms for v in lat)}
    return out


def backlog_slope(rows, skip_s=1.0):
    """上限なしで送り続けたとき、遅さが 1 秒あたり何 ms ずつ伸びるか（最初の skip_s 秒は除いて直線を当てはめる）。"""
    pts = [(r["intended_ms"] / 1000, latency(r)) for r in rows if r["status"] == 200 and r["intended_ms"] >= skip_s * 1000]
    n = len(pts)
    mx, my = sum(x for x, _ in pts) / n, sum(y for _, y in pts) / n
    return round(sum((x - mx) * (y - my) for x, y in pts) / sum((x - mx) ** 2 for x, _ in pts), 1)


def instances(peak_rps, per_instance_rps, target_util=0.7, spare=1):
    """ピークを、1 台あたり per_instance_rps × target_util までで受け、さらに spare 台の予備を足す。"""
    return math.ceil(peak_rps / (per_instance_rps * target_util)) + spare
