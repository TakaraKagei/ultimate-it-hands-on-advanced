"""A01-DATA-007-H2 模範解答：決まりを守ったダッシュボードを、SVG で作る。"""

import json
from datetime import date
from html import escape

INK, GRAY, LIGHT, ACCENT, BG = "#1F2933", "#52606D", "#CBD2D9", "#0F766E", "#FFFFFF"


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def fmt_jp(n, unit):
    """1 億以上は「4.38億円」、1,000 万以上は「7,775万円」、1 万以上は「41.2万件」、% は「11.16%」、それ以外は「9,876件」。"""
    if unit == "%":
        return f"{n:.2f}%"
    if abs(n) >= 1e8:
        return f"{n / 1e8:.2f}億{unit}"
    if abs(n) >= 1e7:
        return f"{n / 1e4:,.0f}万{unit}"
    if abs(n) >= 1e4:
        return f"{n / 1e4:.1f}万{unit}"
    return f"{n:,}{unit}"


def kpi(k):
    """{"label", "value_text", "change_text", "target_text", "status"}。
    change は previous_label（なければ「前年」）と比べる。% の指標は差のポイント。
    status は目標以上なら "ok"、届かなければ "below"。"""
    v, p, t, u = k["value"], k["previous"], k["target"], k["unit"]
    pl = k.get("previous_label", "前年")
    if u == "%":
        change = f"{pl} {p:.2f}% から {v - p:+.2f} pt"
    else:
        change = f"{pl}比 {v / p - 1:+.1%}"
    return {"label": k["label"], "value_text": fmt_jp(v, u), "change_text": change,
            "target_text": f"目標 {fmt_jp(t, u)} の {v / t:.0%}", "status": "ok" if v >= t else "below"}


def bar_svg(items, width=560, row=34, highlight=None, unit=""):
    """横の棒グラフ。大きい順に並べ、0 から始め、値を棒の横に書く。highlight の名前だけ色を付ける。"""
    items = sorted(items, key=lambda x: -x[1])
    top = max(v for _, v in items)
    left, right = 100, 110
    span = width - left - right
    h = row * len(items) + 10
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{h}" viewBox="0 0 {width} {h}">']
    for i, (name, v) in enumerate(items):
        y = 5 + i * row
        w = v / top * span
        col = ACCENT if name == highlight else LIGHT
        out.append(f'<text x="{left - 8}" y="{y + row / 2 + 5}" text-anchor="end" font-size="14" fill="{INK}">{escape(name)}</text>')
        out.append(f'<rect class="bar" data-name="{escape(name)}" data-value="{v}" x="{left}" y="{y + 4}" width="{w:.2f}" height="{row - 10}" fill="{col}"/>')
        out.append(f'<text x="{left + w + 6:.2f}" y="{y + row / 2 + 5}" font-size="13" fill="{INK}">{fmt_jp(v, unit)}</text>')
    out.append("</svg>")
    return "\n".join(out)


def line_svg(points, events=(), width=560, height=220, unit=""):
    """折れ線。points は [(日付の文字列, 値)]。events の日付に縦の線と、その説明を書く。"""
    vals = [v for _, v in points]
    lo, hi = min(vals), max(vals)
    pad = (hi - lo) * 0.1
    lo, hi = lo - pad, hi + pad
    L, R, T, B = 60, 20, 30, 30
    X = lambda i: L + i / (len(points) - 1) * (width - L - R)
    Y = lambda v: T + (hi - v) / (hi - lo) * (height - T - B)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">']
    for frac in (0, 0.5, 1):
        v = lo + (hi - lo) * frac
        out.append(f'<text x="{L - 6}" y="{Y(v) + 4:.1f}" text-anchor="end" font-size="11" fill="{GRAY}">{fmt_jp(round(v), unit)}</text>')
    pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, (_, v) in enumerate(points))
    out.append(f'<polyline class="line" points="{pts}" fill="none" stroke="{ACCENT}" stroke-width="2"/>')
    days = [d for d, _ in points]
    for e in events:
        if e["date"] in days:
            x = X(days.index(e["date"]))
            out.append(f'<line class="event" x1="{x:.1f}" y1="{T}" x2="{x:.1f}" y2="{height - B}" stroke="{GRAY}" stroke-dasharray="4,3"/>')
            out.append(f'<text class="event" x="{x + 4:.1f}" y="{T - 8}" font-size="12" fill="{INK}">{escape(e["text"])}</text>')
    out.append(f'<text x="{L}" y="{height - 8}" font-size="11" fill="{GRAY}">{points[0][0]}</text>')
    out.append(f'<text x="{width - R}" y="{height - 8}" text-anchor="end" font-size="11" fill="{GRAY}">{points[-1][0]}</text>')
    out.append("</svg>")
    return "\n".join(out)


def build(summary):
    """KPI 3 つ ＋ 地域の棒 ＋ 毎日の折れ線の HTML。"""
    tiles = []
    for k in summary["kpis"]:
        d = kpi(k)
        mark = "目標に届いた" if d["status"] == "ok" else "目標まであと少し"
        tiles.append(f'<div class="kpi"><div class="label">{escape(d["label"])}</div><div class="value">{d["value_text"]}</div>'
                     f'<div class="sub">{d["change_text"]}</div><div class="sub">{d["target_text"]}（{mark}）</div></div>')
    regions = [(r["name"], r["sales"]) for r in summary["regions"]]
    top = max(regions, key=lambda x: x[1])[0]
    daily = [tuple(p) for p in summary["daily"]]
    return f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><title>12 月の注文</title>
<style>body{{font-family:sans-serif;color:{INK};background:{BG};margin:24px}} .kpis{{display:flex;gap:16px}}
.kpi{{border:1px solid {LIGHT};padding:12px 16px;min-width:200px}} .label{{font-size:14px}} .value{{font-size:30px;font-weight:bold}}
.sub{{font-size:13px;color:{GRAY}}} h2{{font-size:16px;margin-top:28px}}</style></head><body>
<h1>12 月の注文（{escape(summary["period"])}）</h1>
<div class="kpis">{"".join(tiles)}</div>
<h2>地域別の売上（{escape(top)}がいちばん多い）</h2>
{bar_svg(regions, highlight=top, unit="円")}
<h2>毎日の注文数（12 月 1 日からキャンペーン）</h2>
{line_svg(daily, summary["events"], unit="件")}
</body></html>
"""
