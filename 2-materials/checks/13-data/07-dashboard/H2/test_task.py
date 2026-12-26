"""A01-DATA-007-H2 のチェック内容。"""

import re
import xml.etree.ElementTree as ET

from helpers import TARGET, load

SUMMARY = TARGET / "fixtures" / "summary.json"
NS = {"s": "http://www.w3.org/2000/svg"}


def test_1_数の書き方():
    d = load("dashboard")
    assert d.fmt_jp(412199, "件") == "41.2万件" and d.fmt_jp(437878000, "円") == "4.38億円"
    assert d.fmt_jp(9876, "件") == "9,876件" and d.fmt_jp(11.16, "%") == "11.16%"
    assert d.fmt_jp(77749000, "円") == "7,775万円" and d.fmt_jp(26375000, "円") == "2,638万円"


def test_2_KPIには比べる相手():
    d = load("dashboard")
    k = d.load(SUMMARY)["kpis"]
    assert d.kpi(k[0]) == {"label": "注文数", "value_text": "41.2万件", "change_text": "前年比 +13.9%",
                           "target_text": "目標 42.0万件 の 98%", "status": "below"}
    assert d.kpi(k[2])["change_text"] == "今の画面 9.91% から +1.25 pt" and d.kpi(k[2])["status"] == "ok"


def test_3_棒グラフ():
    d = load("dashboard")
    regions = [(r["name"], r["sales"]) for r in d.load(SUMMARY)["regions"]]
    root = ET.fromstring(d.bar_svg(regions, highlight="関東", unit="円"))
    bars = root.findall("s:rect[@class='bar']", NS)
    names = [b.get("data-name") for b in bars]
    assert names == ["関東", "近畿", "中部", "九州", "中国四国", "東北", "北海道"], "大きい順"
    w = [float(b.get("width")) for b in bars]
    v = [float(b.get("data-value")) for b in bars]
    assert all(abs(wi / w[0] - vi / v[0]) < 0.002 for wi, vi in zip(w, v)), "幅は値に比例（0 から始める）"
    fills = [b.get("fill") for b in bars]
    assert len(set(fills)) == 2 and fills.count(fills[0]) == 1, "色は、強調する 1 本とそれ以外の 2 色"
    texts = "".join(t.text or "" for t in root.findall("s:text", NS))
    assert "1.31億円" in texts, "値を棒の横に書く"


def test_4_折れ線と全体():
    d, c = load("dashboard"), load("chartcheck")
    s = d.load(SUMMARY)
    root = ET.fromstring(d.line_svg([tuple(p) for p in s["daily"]], s["events"], unit="件"))
    ev = [t.text for t in root.findall("s:text[@class='event']", NS)]
    assert ev == ["キャンペーン開始", "クリスマス"]
    html = d.build(s)
    assert html.count('class="kpi"') == 3 and "<svg" in html
    text_colors = set(re.findall(r'<text[^>]*fill="(#[0-9A-Fa-f]{6})"', html)) | set(re.findall(r"[^-]color:(#[0-9A-Fa-f]{6})", html))
    assert text_colors and all(c.contrast_ratio(x, "#FFFFFF") >= 4.5 for x in text_colors), "文字の色は白に対して 4.5:1 以上"
