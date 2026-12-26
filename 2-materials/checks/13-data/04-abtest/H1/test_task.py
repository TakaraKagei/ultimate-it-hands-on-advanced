"""A01-DATA-004-H1 のチェック内容。"""

from helpers import TARGET, load

CSV = TARGET / "fixtures" / "ab_sessions.csv"


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol


def test_1_数える():
    t = load("abtest")
    rows = t.load(CSV)
    assert len(rows) == 42000 and rows[0]["converted"] in (0, 1)
    assert t.counts(rows) == {"A": (2074, 20937), "B": (2350, 21063)}
    assert t.counts(rows, lambda r: r["day"] == 1) == {"A": (142, 1498), "B": (192, 1502)}


def test_2_割合の検定():
    t = load("abtest")
    r = t.two_prop_test(2074, 20937, 2350, 21063)
    assert close(r["diff"], 0.012510969741584818) and close(r["z"], 4.176092662661748)
    assert close(r["p"], 2.965590545356278e-05, 1e-9)
    assert close(r["ci"][0], 0.006641235674741786) and close(r["ci"][1], 0.01838070380842785)
    assert close(t.two_prop_test(50, 500, 50, 500)["p"], 1.0)


def test_3_割り当ての検定と人数():
    t = load("abtest")
    assert close(t.srm_p(20937, 21063), 0.5386755507626599)
    assert t.srm_p(21000, 20200) < 0.0005
    assert t.sample_size(0.10, 0.008) == 22855
    assert t.sample_size(0.10, 0.02) == 3841 and t.sample_size(0.10, 0.004) == 89865


def test_4_ブートストラップ():
    t = load("abtest")
    rows = t.load(CSV)
    ra = [r["revenue"] for r in rows if r["variant"] == "A" and r["converted"]]
    rb = [r["revenue"] for r in rows if r["variant"] == "B" and r["converted"]]
    lo, hi = t.bootstrap_diff_ci(ra, rb, n_boot=1000, seed=0)
    assert lo < 0 < hi, "注文 1 件の金額の差は、0 をはさむ"
    assert -90 < lo < -45 and 15 < hi < 55
