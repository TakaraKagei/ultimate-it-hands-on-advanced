"""A01-OPS-001-H2 のチェック内容。"""

import json

from helpers import TARGET, load

FIX = TARGET / "fixtures"
CFG = json.loads((FIX / "rules.json").read_text(encoding="utf-8"))
INC = json.loads((FIX / "incidents.json").read_text(encoding="utf-8"))


def test_1_バーンレートと窓():
    b = load("burn")
    assert abs(b.burn_rate(1000, 1, 0.999) - 1) < 1e-9 and abs(b.burn_rate(1000, 20, 0.999) - 20) < 1e-9 and b.burn_rate(0, 0, 0.999) == 0
    assert b.rolling([(1, 0), (2, 1), (3, 0), (4, 1)], 2) == [(1, 0), (3, 1), (5, 1), (7, 1)]
    assert b.episodes([False, True, True, False, True]) == [(1, 3), (4, 5)] and b.episodes([]) == []


def test_2_読む():
    b = load("burn")
    s = b.load_month(FIX / "month.csv")
    assert len(s) == 43200 and sum(t for t, _ in s) == 28_077_102 and sum(x for _, x in s) == 26_157


def test_3_決まりを比べる():
    b = load("burn")
    s = b.load_month(FIX / "month.csv")
    r = CFG["rules"]
    got = {n: b.score(b.episodes(b.firing(s, rule, CFG["slo"])), INC) for n, rule in r.items()}
    assert got["naive_10m"]["false"] == 154, "単純な決まりは、障害でないときにたくさん鳴る"
    assert got["burn_1h"]["detected"]["大きな障害"] == 2 and got["burn_1h"]["reset"]["大きな障害"] == 57
    assert got["mw_page_1h"]["reset"]["大きな障害"] == 4, "短い窓を足すと、すぐ鳴りやむ"
    assert got["mw_page_6h"]["detected"]["じわじわ続く失敗"] == 258
    assert all(got[n]["detected"]["短いまばたき"] is None for n in ("burn_1h", "mw_page_1h", "mw_page_6h", "mw_ticket_3d"))
    assert got["mw_ticket_3d"]["detected"]["小さな失敗が 2 日"] == 984


def test_4_ページの組み合わせ():
    b = load("burn")
    s = b.load_month(FIX / "month.csv")
    r = CFG["rules"]
    f = [x or y for x, y in zip(b.firing(s, r["mw_page_1h"], 0.999), b.firing(s, r["mw_page_6h"], 0.999))]
    sc = b.score(b.episodes(f), INC)
    assert sc["false"] == 0
    assert [n for n, d in sc["detected"].items() if d is not None] == ["大きな障害", "じわじわ続く失敗", "夜の 2 時間の不調"]
