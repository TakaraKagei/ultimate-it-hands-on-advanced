"""A01-DATA-007-H1 のチェック内容。"""

from helpers import TARGET, load

SPEC = TARGET / "fixtures" / "yamada_dashboard.json"


def close(a, b, tol=1e-3):
    return abs(a - b) <= tol


def test_1_コントラスト():
    c = load("chartcheck")
    assert close(c.relative_luminance("#FFFFFF"), 1.0) and close(c.relative_luminance("#000000"), 0.0)
    assert close(c.contrast_ratio("#000000", "#FFFFFF"), 21.0)
    assert close(c.contrast_ratio("#FFFFFF", "#AAAAAA"), 2.3231)
    assert close(c.contrast_ratio("#767676", "#FFFFFF"), 4.5422)
    assert close(c.contrast_ratio("#1F2933", "#FFFFFF"), 14.7551)


def test_2_色の仲間とうそつき係数():
    c = load("chartcheck")
    assert [c.hue_family(x) for x in ("#D62728", "#2CA02C", "#1F77B4", "#0F766E", "#AAAAAA")] == ["red", "green", "other", "other", "other"]
    assert close(c.lie_factor([110, 120], 0), 1.0)
    assert close(c.lie_factor([110, 120], 100), (20 / 10 - 1) / (120 / 110 - 1))
    assert close(c.lie_factor([17146000, 131426000], 15000000), 7.9897)


def test_3_ひとつのグラフ():
    c = load("chartcheck")
    good = {"type": "bar", "unit": "円", "data": [["a", 3], ["b", 2]], "colors": ["#0F766E"], "text_color": "#1F2933"}
    assert c.check_chart(good) == []
    assert c.check_chart(dict(good, data=[["a", 2], ["b", 3]])) == ["unsorted"]
    assert c.check_chart(dict(good, data=[["1月", 2], ["2月", 3]], ordinal=True)) == [], "順番のある分類は並べかえない"
    assert c.check_chart(dict(good, text_color="#999999")) == ["low_contrast"]
    assert c.check_chart(dict(good, text_color="#888888", large_text=True)) == [], "大きい文字は 3:1 でよい"
    assert c.check_chart(dict(good, text_color="#888888")) == ["low_contrast"]
    assert c.check_chart({"type": "kpi", "unit": "件", "data": [["x", 1]], "compare": True, "text_color": "#000000"}) == []


def test_4_山田さんのダッシュボード():
    c = load("chartcheck")
    got = c.check_dashboard(c.load(SPEC))
    assert got == {
        "orders": ["no_unit", "kpi_no_context"],
        "region_bar": ["bar_zero", "unsorted", "many_colors", "red_green", "no_unit"],
        "region_pie": ["pie_slices", "many_colors", "red_green"],
        "daily_dual": ["dual_axis"],
        "yoy": ["red_green"],
        "note": ["low_contrast"],
    }
