"""A01-START-003-H2 のチェック内容。data/ の値は、教材を作るときに実際に測ったもの。"""

from helpers import TARGET, load

DATA = TARGET / "data"


def ci(m, before, after):
    low, high = m.bootstrap_ratio(m.load(DATA / before), m.load(DATA / after))
    assert low <= high, f"区間の下（{low}）は、上（{high}）以下のはずです"
    return low, high


def test_1_ファイルを読む():
    m = load("compare")
    xs = m.load(DATA / "quiet_before.txt")
    assert len(xs) == 200, f"quiet_before.txt には200個の値があるはずですが、{len(xs)}個でした（# の行は飛ばそう）"
    assert all(isinstance(x, float) for x in xs)


def test_2_中央値の比():
    m = load("compare")
    r = m.ratio([1.0, 2.0, 3.0], [2.0, 4.0, 6.0])
    assert abs(r - 2.0) < 1e-9, f"中央値2と4の比（after/before）は 2.0 のはずですが、{r}でした"


def test_3_同じコードは差があるとは言えない():
    m = load("compare")
    low, high = ci(m, "noisy_before.txt", "noisy_again.txt")
    assert low < 1 < high, f"同じコードを測り直しただけなので、区間（{low:.3f}〜{high:.3f}）は1をまたぐはずです"
    assert m.verdict(low, high) == "差があるとは言えない"


def test_4_小さな差でも静かに何度も測れば見分けられる():
    m = load("compare")
    low, high = ci(m, "quiet_before.txt", "quiet_small.txt")
    assert high < 1, f"山田さんの変更は、静かな環境ではわずかに速い（区間の上が1未満）はずですが、{low:.4f}〜{high:.4f}でした"
    assert m.verdict(low, high) == "速くなった"
    low, high = ci(m, "quiet_small.txt", "quiet_before.txt")
    assert m.verdict(low, high) == "遅くなった", "before と after を入れかえると「遅くなった」になるはずです"


def test_5_辞書の版は大きく速い():
    m = load("compare")
    low, high = ci(m, "quiet_before.txt", "quiet_dict.txt")
    assert high < 0.1, f"辞書で引く版は、10倍以上速い（比が0.1未満）はずですが、{low:.3f}〜{high:.3f}でした"
