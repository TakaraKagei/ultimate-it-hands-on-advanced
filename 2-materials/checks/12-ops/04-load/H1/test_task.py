"""A01-OPS-004-H1 のチェック内容。"""

from helpers import TARGET, load

FIX = TARGET / "fixtures"
RATES = [50, 100, 125, 150, 160, 175, 200, 250, 300]
WIN = {r: (i * 8000, (i + 1) * 8000) for i, r in enumerate(RATES)}


def test_1_時間の測り方():
    t = load("loadtest")
    r = {"intended_ms": 0.0, "sent_ms": 10.0, "done_ms": 55.0}
    assert t.latency(r) == 55.0 and t.latency(r, "sent") == 45.0, "送るはずだった時刻から測る"
    assert t.pct([5, 1, 3, 2, 4], 0.5) == 3 and t.pct([], 0.5) is None


def test_2_段ごとにまとめる():
    t = load("loadtest")
    st = t.steps(t.load(FIX / "client-ramp.jsonl"), 8)
    assert [s["rate"] for s in st] == RATES
    s150 = st[3]
    assert (s150["ok"], s150["shed"], s150["throughput"], s150["p99"]) == (1200, 0, 150.0, 82.9)
    s300 = st[-1]
    assert (s300["sent"], s300["shed"], s300["throughput"], s300["p99"]) == (2400, 1094, 163.2, 321.5), "量を増やしても、さばける数は増えない"
    assert t.capacity(st, 300) == 160 and t.capacity(st, 100) == 150 and t.capacity(st, 10) is None


def test_3_リトルの法則():
    t = load("loadtest")
    s = t.load(FIX / "server-ramp.jsonl")
    for r in (50, 150):
        a, b = WIN[r]
        x = t.little(s, a + 1000, b)
        assert abs(x["L"] - x["lambda_W"]) / x["L"] < 0.01, "中にいる数の平均 ＝ 1 秒あたりの件数 × 中にいる時間"
    assert t.little(s, WIN[50][0] + 1000, WIN[50][1]) == {"lambda": 50.0, "W_ms": 25.48, "L": 1.273, "lambda_W": 1.274}


def test_4_利用率と処理の時間():
    t = load("loadtest")
    s = t.load(FIX / "server-ramp.jsonl")
    assert t.utilization(s, 4, WIN[50][0] + 1000, WIN[50][1]) == 0.318
    assert t.utilization(s, 4, WIN[150][0] + 1000, WIN[150][1]) == 0.944
    assert t.service_ms([r for r in s if r["arrive_ms"] < WIN[150][1]]) == 25.06, "1 件は 20ms のつもりでも、実際は約 25ms"
