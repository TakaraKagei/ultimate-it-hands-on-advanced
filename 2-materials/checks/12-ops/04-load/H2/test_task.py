"""A01-OPS-004-H2 のチェック内容。"""

import math

from helpers import TARGET, load

FIX = TARGET / "fixtures"
RATES = [50, 100, 125, 150, 160, 175, 200, 250, 300]
WIN = {r: (i * 8000, (i + 1) * 8000) for i, r in enumerate(RATES)}


def test_1_待ち行列の式():
    c = load("capacity")
    assert abs(c.erlang_c(1, 30, 40) - 0.75) < 1e-12, "係 1 人なら、待たされる確率は利用率"
    assert abs(c.mmc_wait_ms(1, 30, 40) - 75.0) < 1e-9 and c.mmc_wait_ms(4, 160, 40) == math.inf
    assert abs(c.erlang_c(2, 1, 1) - 1 / 3) < 1e-12
    assert c.scv([2, 2, 2]) == 0 and c.scv([1, 3]) == 0.25
    assert abs(c.gg_wait_ms(1, 30, 40, 1, 1) - 75.0) < 1e-9 and abs(c.gg_wait_ms(1, 30, 40, 0, 0.5) - 18.75) < 1e-9


def test_2_予想と実測():
    c = load("capacity")
    t = load("loadtest")
    s = t.load(FIX / "server-ramp.jsonl")
    a, b = WIN[150]
    meas = c.measured_wait_ms(s, a + 1000, b)
    assert meas == 9.33
    mu = 1000 / t.service_ms([r for r in s if r["arrive_ms"] < b])
    mm = c.mmc_wait_ms(4, 150, mu)
    gg = c.gg_wait_ms(4, 150, mu, 0, 0.1706)
    assert mm > 8 * meas and abs(gg - meas) < 2.5, "着き方と処理のばらつきを入れると、実測に近づく"


def test_3_測り方のくせ():
    c = load("capacity")
    t = load("loadtest")
    o = c.omission(t.load(FIX / "client-closed.jsonl"), t.load(FIX / "client-open.jsonl"))
    assert o == {"closed": {"count": 2576, "q": 89.1, "slow": 24}, "open": {"count": 2580, "q": 982.8, "slow": 282}}


def test_4_あふれと台数():
    c = load("capacity")
    t = load("loadtest")
    assert c.backlog_slope(t.load(FIX / "client-unbounded.jsonl")) == 426.5
    assert c.instances(1200, 150) == 13 and c.instances(1200, 163, 0.7, 0) == 11 and c.instances(1200, 163, 1.0, 0) == 8
