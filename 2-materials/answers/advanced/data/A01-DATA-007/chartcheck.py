"""A01-DATA-007-H1 模範解答：グラフの設計を、決まりで確かめる。"""

import colorsys
import json

RULES = ["bar_zero", "unsorted", "pie_slices", "dual_axis", "many_colors", "red_green",
         "low_contrast", "no_unit", "kpi_no_context"]


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _rgb(hex_color):
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def relative_luminance(hex_color):
    """WCAG の相対輝度。"""
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in _rgb(hex_color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(a, b):
    """WCAG のコントラスト比（1〜21）。"""
    la, lb = sorted((relative_luminance(a), relative_luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def hue_family(hex_color):
    """"red"・"green"・"other"。色の濃さ（彩度）が 0.4 未満なら "other"。"""
    h, l, s = colorsys.rgb_to_hls(*_rgb(hex_color))
    deg = h * 360
    if s < 0.4:
        return "other"
    if deg < 20 or deg >= 340:
        return "red"
    if 80 <= deg < 160:
        return "green"
    return "other"


def lie_factor(values, y_min):
    """棒の下を y_min で切ったとき、見た目の差 ÷ データの差（1 なら正直）。"""
    lo, hi = min(values), max(values)
    shown = (hi - y_min) / (lo - y_min) - 1
    real = hi / lo - 1
    return shown / real


def check_chart(chart, background="#FFFFFF"):
    """決まりに合わないもののリスト（RULES の順）。"""
    t = chart["type"]
    vals = [v for _, v in chart.get("data", [])]
    found = []
    if t == "bar" and chart.get("y_min", 0) not in (0, None):
        found.append("bar_zero")
    if t == "bar" and not chart.get("ordinal", False) and vals != sorted(vals, reverse=True):
        found.append("unsorted")
    if t == "pie" and len(vals) > 5:
        found.append("pie_slices")
    if chart.get("y2"):
        found.append("dual_axis")
    if len(set(chart.get("colors", []))) > 5:
        found.append("many_colors")
    fams = {hue_family(c) for c in chart.get("colors", [])}
    if {"red", "green"} <= fams:
        found.append("red_green")
    need = 3 if chart.get("large_text") else 4.5
    if contrast_ratio(chart.get("text_color", "#000000"), background) < need:
        found.append("low_contrast")
    if t in ("bar", "line", "kpi") and not chart.get("unit"):
        found.append("no_unit")
    if t == "kpi" and not chart.get("compare"):
        found.append("kpi_no_context")
    return found


def check_dashboard(dash):
    """{グラフの id: 見つかったもの}（見つかったものがあるグラフだけ）。"""
    out = {}
    for c in dash["charts"]:
        f = check_chart(c, dash.get("background", "#FFFFFF"))
        if f:
            out[c["id"]] = f
    return out
